from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, time, hashlib, secrets
from engine import Warehouse, scenario, SCENARIOS

HERE = Path(__file__).resolve().parent
PLAN_CACHE = {}
PLAN_TTL = 180


def planner_model():
    return json.loads((HERE / 'artifacts/planner-model.json').read_text())


def execute(name, n, strategy="static", plan=None, preview=False):
    w = Warehouse(n=n, seed=812)
    t = time.perf_counter()
    try:
        initial = w.snapshot(0)
        records = []
        plans = []
        model = planner_model() if strategy == "adaptive" else None
        deadline = time.monotonic() + 20
        w.db.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
        for s in (SCENARIOS if name == "sequence" else (name,)):
            if time.monotonic() > deadline:
                raise TimeoutError("local replay budget expired")
            c, sv = scenario(s, w)
            start = time.perf_counter()
            manifest = w.plan(c, sv, strategy, model)
            manifest["scenario"] = s
            plans.append(manifest)
            approved_hash = None if preview else plan[len(plans) - 1]["plan_sha256"]
            result = w.apply(c, sv, strategy=strategy, planner=model, approved_hash=approved_hash)
            result.update(
                scenario=s,
                end_to_end_ms_including_hash_and_oracle=round(
                    (time.perf_counter() - start) * 1e3, 3
                ),
            )
            records.append(result)
        return {
            "label": "SYNTHETIC LOCAL DATA · NO PRODUCTION WAREHOUSE",
            "plans": plans,
            "events_initial": n,
            "initial": initial,
            "runs": records,
            "historical_snapshot_unchanged": initial == w.snapshot(0),
            "total_after_initialization_ms": round((time.perf_counter() - t) * 1e3, 3),
        }
    finally:
        w.close()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    timeout = 10

    def send(self, status, data, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        )
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, obj):
        self.send(status, json.dumps(obj).encode(), "application/json")

    def do_GET(self):
        static = {
            "/": ("web/index.html", "text/html; charset=utf-8"),
            "/app.js": ("web/app.js", "text/javascript"),
            "/style.css": ("web/style.css", "text/css"),
        }
        if self.path in static:
            f, ctype = static[self.path]
            self.send(200, (HERE / f).read_bytes(), ctype)
        elif self.path == "/api/scenarios":
            self.reply(
                200, {"scenarios": ["sequence", *SCENARIOS], "sizes": [10000, 100000, 300000]}
            )
        elif self.path == "/api/adaptive-benchmark":
            p = HERE / 'artifacts/adaptive-benchmark.json'
            if p.exists():
                self.send(200, p.read_bytes(), "application/json")
            else:
                self.reply(404, {"error": "No measured benchmark recorded"})
        elif self.path == "/api/benchmark":
            p = HERE / 'artifacts/benchmark.json'
            if p.exists():
                self.send(200, p.read_bytes(), "application/json")
            else:
                self.reply(404, {"error": "No measured benchmark recorded"})
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if self.path not in ("/api/run", "/api/plan"):
            return self.reply(404, {"error": "Not found"})
        # local-only DNS/CSRF boundaries; no cross-origin data, no arbitrary uploads.
        if self.headers.get("Host") not in (
            "127.0.0.1:" + str(self.server.server_port),
            "localhost:" + str(self.server.server_port),
        ):
            return self.reply(403, {"error": "Local host required"})
        if self.headers.get("Origin") not in (
            None,
            "http://127.0.0.1:" + str(self.server.server_port),
            "http://localhost:" + str(self.server.server_port),
        ):
            return self.reply(403, {"error": "Cross-origin request rejected"})
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                raise ValueError()
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError()

            def unique(pairs):
                d = {}
                for k, v in pairs:
                    if k in d:
                        raise ValueError()
                    d[k] = v
                return d

            spec = json.loads(self.rfile.read(length), object_pairs_hook=unique)
            if (
                not isinstance(spec, dict)
                or set(spec)
                != (
                    {"scenario", "events", "strategy"}
                    if self.path == "/api/plan"
                    else {"scenario", "events", "strategy", "plan_id", "acknowledged"}
                )
                or spec["scenario"] not in (*SCENARIOS, "sequence")
                or type(spec["events"]) is not int
                or spec["events"] not in (10000, 100000, 300000)
            ):
                raise ValueError()
            if spec["strategy"] not in ("static", "adaptive"):
                raise ValueError()
            if self.path == "/api/run" and (
                spec["acknowledged"] is not True or not isinstance(spec["plan_id"], str)
            ):
                raise ValueError()
        except (ValueError, TypeError, UnicodeError):
            return self.reply(400, {"error": "Select an approved scenario and size"})
        try:
            if self.path == "/api/plan":
                # Deterministic sandbox preview executes isolated replay to establish exact next parent.
                # Review must precede final accepted run, no external state changes either way.
                dry = execute(spec["scenario"], spec["events"], spec["strategy"], preview=True)
                token = secrets.token_hex(16)
                PLAN_CACHE.clear()
                PLAN_CACHE[token] = {
                    "created": time.monotonic(),
                    "scenario": spec["scenario"],
                    "events": spec["events"],
                    "strategy": spec["strategy"],
                    "plans": dry["plans"],
                }
                self.reply(
                    200,
                    {
                        "plan_id": token,
                        "label": "LOCAL SANDBOX PREVIEW · NOT APPROVAL",
                        "expires_seconds": PLAN_TTL,
                        "plans": dry["plans"],
                    },
                )
                return
            pending = PLAN_CACHE.pop(spec["plan_id"], None)
            if (
                not pending
                or time.monotonic() - pending["created"] > PLAN_TTL
                or pending["scenario"] != spec["scenario"]
                or pending["events"] != spec["events"]
                or pending["strategy"] != spec["strategy"]
            ):
                return self.reply(
                    409,
                    {"error": "Stale, consumed or changed approval scope; prepare a new manifest"},
                )
            result = execute(spec["scenario"], spec["events"], spec["strategy"], pending["plans"])
            self.reply(200, result)
        except Exception:
            self.reply(500, {"error": "Pipeline failed; no fabricated result"})


if __name__ == "__main__":
    from argparse import ArgumentParser

    p = ArgumentParser()
    p.add_argument("--port", type=int, default=8759)
    a = p.parse_args()
    print(f"DataChronos local: http://127.0.0.1:{a.port}", flush=True)
    HTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
