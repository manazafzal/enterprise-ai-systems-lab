"""Loopback-only demonstration server; not a production auth boundary."""

from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, argparse, threading
from engine import *

ROOT = Path(__file__).parent
LOCK = threading.Lock()


def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON key")
        obj[k] = v
    return obj


def strict_load(s):
    return json.loads(
        s,
        object_pairs_hook=unique_pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")),
    )


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, data, ctype="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none';"
            " frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        files = {
            "/": ("web/index.html", "text/html; charset=utf-8"),
            "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("web/style.css", "text/css; charset=utf-8"),
            "/api/benchmark": ("artifacts/benchmark.json", "application/json"),
            "/api/cpu-probe": ("artifacts/cpu_probe.json", "application/json"),
        }
        if self.path == "/api/health":
            return self.send_data(
                200,
                {
                    "status": "local-stage",
                    "policies": POLICIES,
                    "scenarios": SCENARIOS,
                    "max_requests": MAX_REQUESTS,
                },
            )
        if self.path not in files:
            return self.send_data(404, {"error": "NOT_FOUND"})
        p, mt = files[self.path]
        self.send_data(200, (ROOT / p).read_bytes(), mt)

    def do_POST(self):
        if self.path != "/api/simulate":
            return self.send_data(404, {"error": "NOT_FOUND"})
        if self.headers.get("Origin") and self.headers["Origin"] != f'http://{self.headers.get("Host")}':
            return self.send_data(403, {"error": "ORIGIN_MISMATCH"})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send_data(415, {"error": "JSON_REQUIRED"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= 524288:
                return self.send_data(413, {"error": "INPUT_LIMIT"})
            data = strict_load(self.rfile.read(n).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("object required")
            if set(data) == {"trace"}:
                trace = data["trace"]
            elif set(data) == {"seed", "count", "scenario"}:
                trace = workload(data["seed"], data["count"], data["scenario"])
            else:
                raise ValueError("invalid request fields")
            parse_trace(trace)
        except (ValueError, TypeError, UnicodeError, RecursionError) as ex:
            return self.send_data(400, {"error": "INVALID_TRACE", "detail": str(ex)[:120]})
        if not LOCK.acquire(blocking=False):
            return self.send_data(429, {"error": "LOCAL_SIMULATOR_BUSY"})
        try:
            self.send_data(200, compare(trace, 4000))
        finally:
            LOCK.release()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8793)
    args = p.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"InferMesh local stage: http://127.0.0.1:{srv.server_port}", flush=True)
    srv.serve_forever()
