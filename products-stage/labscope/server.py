from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, threading, argparse, re, hashlib
import core

ROOT = Path(__file__).resolve().parent
LOCK = threading.BoundedSemaphore(2)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, mime="application/json"):
        if isinstance(body, dict):
            body = core.canonical(body)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors"
            " 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def allowed_host(self):
        return self.headers.get("Host") in (
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        )

    def do_GET(self):
        if not self.allowed_host():
            return self.send(403, {"error": "host rejected"})
        if self.path == "/health":
            return self.send(200, {"status": "ok", "version": core.VERSION, "predefined_only": True})
        if self.path == "/catalog":
            return self.send(
                200,
                {
                    "families": core.FAMILIES,
                    "solvers": core.SOLVERS,
                    "heldout_note": (
                        "Public family-level split, not secret holdout; authored synthetic fixtures only"
                    ),
                },
            )
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
        }
        if self.path in files:
            file, mime = files[self.path]
            return self.send(200, (ROOT / "static" / file).read_bytes(), mime)
        m = re.fullmatch("/runs/([a-f0-9]{64})", self.path)
        if m:
            p = self.server.store / (m.group(1) + ".json")
            if not p.is_file():
                return self.send(404, {"error": "not found"})
            if p.stat().st_size > core.MAX_MANIFEST_BYTES:
                return self.send(409, {"error": "manifest size failure"})
            raw = p.read_bytes()
            try:
                e = core.strict_load(raw)
                good = core.verify(e) and e["sha256"] == m.group(1)
            except (ValueError, KeyError, TypeError, RecursionError):
                good = False
            return self.send(200, raw) if good else self.send(409, {"error": "manifest integrity failure"})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed_host():
            return self.send(403, {"error": "host rejected"})
        if self.path != "/run":
            return self.send(404, {"error": "not found"})
        if self.headers.get("Origin") and self.headers["Origin"] not in (
            f"http://127.0.0.1:{self.server.server_port}",
            f"http://localhost:{self.server.server_port}",
        ):
            return self.send(403, {"error": "origin rejected"})
        if self.headers.get("Transfer-Encoding"):
            return self.send(400, {"error": "unsupported encoding"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send(400, {"error": "bad length"})
        if not 1 <= n <= 256:
            return self.send(413, {"error": "request limit"})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(415, {"error": "JSON required"})

        def unique(items):
            out = {}
            for k, v in items:
                if k in out:
                    raise ValueError("duplicate")
                out[k] = v
            return out

        try:
            j = json.loads(self.rfile.read(n), object_pairs_hook=unique)
            if (
                not isinstance(j, dict)
                or set(j) != {"split", "candidate"}
                or j["split"] not in core.FAMILIES
                or j["candidate"] not in core.SOLVERS
            ):
                raise ValueError()
        except (ValueError, TypeError):
            return self.send(400, {"error": "invalid predefined job"})
        if not LOCK.acquire(blocking=False):
            return self.send(429, {"error": "busy"})
        try:
            with self.server.store_lock:
                if self.server.store.exists() and len(list(self.server.store.glob("*.json"))) >= 200:
                    return self.send(507, {"error": "local run store at capacity"})
                return self.send(200, core.run(j["split"], j["candidate"], self.server.store))
        finally:
            LOCK.release()

    def log_message(self, *args):
        pass


def make_server(port=8767, store=None):
    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    http.store = Path(store or ROOT / "runs")
    http.store_lock = threading.Lock()
    return http


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8767)
    p.add_argument("--store", type=Path)
    a = p.parse_args()
    s = make_server(a.port, a.store)
    print("LabScope: http://127.0.0.1:%s" % s.server_port, flush=True)
    s.serve_forever()
