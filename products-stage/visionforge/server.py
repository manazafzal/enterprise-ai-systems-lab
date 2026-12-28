from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import argparse, threading, re, json
import core

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def allowed(self):
        return self.headers.get("Host") in (
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        )

    def send(self, status, b, mime="application/json"):
        if isinstance(b, dict):
            b = core.canonical(b)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self';"
            " frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self.allowed():
            return self.send(403, {"error": "host"})
        if self.path == "/health":
            return self.send(
                200,
                {
                    "status": "ok",
                    "source": "synthetic training + pinned public photo release-evidence",
                    "version": core.VERSION,
                    "automatic_release_enabled": False,
                },
            )
        if self.path == "/release-evidence":
            return self.send(200, core.real_release_evidence())
        if self.path == "/catalog":
            return self.send(200, {"budgets": core.BUDGETS, "splits": core.SPLITS, "policies": core.POLICIES})
        paths = {
            "/": ("index.html", "text/html"),
            "/app.js": ("app.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
        }
        if self.path in paths:
            p, m = paths[self.path]
            return self.send(200, (ROOT / "static" / p).read_bytes(), m)
        g = re.fullmatch(r"/image/(heldout|negative)/(\d{1,3})\.png", self.path)
        if g:
            try:
                return self.send(200, core.png(g.group(1), int(g.group(2))), "image/png")
            except ValueError:
                return self.send(404, {"error": "not found"})
        g = re.fullmatch(r"/runs/([a-f0-9]{64})", self.path)
        if g:
            p = self.server.store / (g.group(1) + ".json")
            if not p.is_file():
                return self.send(404, {"error": "not found"})
            try:
                b = p.read_bytes()
                e = json.loads(b)
                assert e["sha256"] == g.group(1) == core.sha(e["manifest"])
            except (ValueError, KeyError, TypeError, AssertionError):
                return self.send(409, {"error": "manifest integrity"})
            return self.send(200, b)
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return self.send(403, {"error": "host"})
        if self.path != "/run":
            return self.send(404, {"error": "not found"})
        if self.headers.get("Origin") and self.headers["Origin"] not in (
            f"http://localhost:{self.server.server_port}",
            f"http://127.0.0.1:{self.server.server_port}",
        ):
            return self.send(403, {"error": "origin"})
        if self.headers.get("Transfer-Encoding"):
            return self.send(400, {"error": "encoding"})
        try:
            n = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self.send(400, {"error": "length"})
        if not 1 <= n <= 128:
            return self.send(413, {"error": "request too large"})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(415, {"error": "json required"})

        def uniq(pairs):
            d = {}
            for k, v in pairs:
                if k in d:
                    raise ValueError()
                d[k] = v
            return d

        try:
            d = json.loads(self.rfile.read(n), object_pairs_hook=uniq)
            if (
                not isinstance(d, dict)
                or set(d) != {"budget"}
                or type(d["budget"]) is not int
                or d["budget"] not in core.BUDGETS
            ):
                raise ValueError()
        except (ValueError, TypeError):
            return self.send(400, {"error": "predefined budget only"})
        if not LOCK.acquire(False):
            return self.send(429, {"error": "busy"})
        try:
            if self.server.store.exists() and len(list(self.server.store.glob("*.json"))) >= 100:
                return self.send(507, {"error": "store capacity"})
            try:
                e = core.run(d["budget"])
                core.persist(self.server.store, e)
            except (ValueError, RuntimeError, ArithmeticError):
                return self.send(
                    422,
                    {
                        "error": "INVALID_OR_UNVERIFIED_MODEL_EVIDENCE",
                        "release_decision": "BLOCK",
                        "automatic_release_enabled": False,
                    },
                )
            return self.send(200, e)
        finally:
            LOCK.release()

    def log_message(self, *args):
        pass


def make_server(port=8768, store=None):
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    s.store = Path(store or ROOT / "runs")
    return s


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8768)
    p.add_argument("--store", type=Path)
    a = p.parse_args()
    s = make_server(a.port, a.store)
    print("VisionForge: http://127.0.0.1:" + str(s.server_port), flush=True)
    s.serve_forever()
