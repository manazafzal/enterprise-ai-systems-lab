"""Loopback-only API for synthetic normalized traces; no production endpoint."""

import json, pathlib, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from atlas import analyze
from demo import run
from replay import minimize
from multi_cases import execute_case, CASES

ROOT = pathlib.Path(__file__).parent
LIMIT = 2_000_000


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, separators=(',', ':')).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send(200, (ROOT / "web/index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/evidence":
            self.send(200, run())
        else:
            self.send(404, {"error": "not_found"})

    def do_POST(self):
        if self.path not in ("/api/analyze", "/api/reproduce", "/api/multifault"):
            return self.send(404, {"error": "not_found"})
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.send(415, {"error": "json_required"})
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= LIMIT:
                return self.send(413, {"error": "body_limit"})

            def strict(pairs):
                out = {}
                for k, v in pairs:
                    if k in out:
                        raise ValueError("duplicate key")
                    out[k] = v
                return out

            data = json.loads(self.rfile.read(n), object_pairs_hook=strict)
            if self.path == "/api/multifault":
                if (
                    type(data) is not dict
                    or set(data) != {"case_id"}
                    or not isinstance(data["case_id"], str)
                ):
                    raise ValueError("invalid fixture")
                return self.send(200, execute_case(data["case_id"]))
            if self.path == "/api/reproduce":
                if (
                    type(data) is not dict
                    or set(data) != {"case_id"}
                    or not isinstance(data["case_id"], str)
                ):
                    raise ValueError("invalid fixture")
                return self.send(200, minimize(data["case_id"]))
            if type(data) is not dict or set(data) - {"spans", "normal"} or "spans" not in data:
                raise ValueError("invalid request")
            self.send(200, analyze(data["spans"], data.get("normal")))
        except (ValueError, TypeError, KeyError, RecursionError):
            self.send(400, {"error": "invalid_trace_payload"})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8789)
    a = p.parse_args()
    print(f"Local fixture console: http://127.0.0.1:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
