from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore
import json, sys, math
from planning_review import plan, review, operator_case

ROOT = Path(__file__).parent
LOCK = BoundedSemaphore(2)


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out


def bad_constant(x):
    raise ValueError("nonfinite")


class Handler(BaseHTTPRequestHandler):
    server_version = "SupplyMesh-local/0.1"

    def response(self, status, body, ctype="application/json"):
        b = (
            body
            if isinstance(body, bytes)
            else json.dumps(body, allow_nan=False, separators=(",", ":")).encode()
        )
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self';style-src 'self' 'unsafe-inline';script-src 'self' 'unsafe-inline';object-src"
            " 'none';base-uri 'none';frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/":
            self.response(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/v1/case":
            self.response(200, (ROOT / "data/case.json").read_bytes())
        elif self.path == "/api/v1/health":
            self.response(200, {"status": "ok", "scope": "loopback synthetic sandbox only"})
        else:
            self.response(404, {"error": "not_found"})

    def do_POST(self):
        if self.path not in ("/api/v1/optimize", "/api/v1/review"):
            return self.response(404, {"error": "not_found"})
        origin = self.headers.get("Origin")
        if origin and origin != "http://" + self.headers.get("Host", ""):
            return self.response(403, {"error": "origin_mismatch"})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.response(415, {"error": "application/json required"})
        try:
            n = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return self.response(400, {"error": "invalid_content_length"})
        if not 0 < n <= 4096:
            return self.response(413, {"error": "input_size"})
        try:
            data = json.loads(self.rfile.read(n), object_pairs_hook=unique, parse_constant=bad_constant)
            if self.path == "/api/v1/optimize":
                operator_case(data)
        except (ValueError, UnicodeError, OverflowError):
            return self.response(400, {"error": "invalid_input"})
        if self.path == "/api/v1/review":
            try:
                return self.response(200, review(data))
            except ValueError:
                return self.response(400, {"error": "invalid_review"})
            except PermissionError:
                return self.response(403, {"error": "unknown_expired_or_changed_plan"})
            except FileExistsError:
                return self.response(409, {"error": "review_already_recorded"})
        if not LOCK.acquire(blocking=False):
            return self.response(429, {"error": "busy_retry_later"})
        try:
            d = plan(data)
            self.response(200, d)
        except Exception:
            self.response(500, {"error": "solver_error"})
        finally:
            LOCK.release()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8788
    print(f"Local only: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
