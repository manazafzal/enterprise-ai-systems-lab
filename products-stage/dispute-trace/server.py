import json, pathlib, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from engine import analyze
from demo import run

ROOT = pathlib.Path(__file__).parent


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def trusted_local_request(self):
        # Bind request authority to actual local port, not caller-controlled Host.
        allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        return host in allowed and (origin is None or origin == "http://" + host)

    def do_GET(self):
        if not self.trusted_local_request():
            return self.send(403, {"error": "untrusted_request_origin"})
        if self.path in ("/", "/index.html"):
            self.send(200, (ROOT / "web/index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/evidence":
            self.send(200, run())
        else:
            self.send(404, {"error": "not_found"})

    def do_POST(self):
        if not self.trusted_local_request():
            return self.send(403, {"error": "untrusted_request_origin"})
        if self.path != "/api/analyze":
            return self.send(404, {"error": "not_found"})
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.send(415, {"error": "json_required"})
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 500000:
                return self.send(413, {"error": "body_limit"})

            def strict(pairs):
                out = {}
                for k, v in pairs:
                    if k in out:
                        raise ValueError("duplicate key")
                    out[k] = v
                return out

            self.send(200, analyze(json.loads(self.rfile.read(n), object_pairs_hook=strict)))
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
            self.send(400, {"error": "invalid_fixture"})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8790)
    a = p.parse_args()
    print(f"http://127.0.0.1:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
