from __future__ import annotations
import os, sys, threading, subprocess, tempfile, time, signal, re, json, hashlib, secrets, http.client, socket
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from pathlib import Path
from urllib.parse import urlsplit
from collections import deque

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "products-stage"
SLUGS = (
    "agentproof",
    "contractops",
    "datachronos",
    "dispute-trace",
    "incident-atlas",
    "infermesh",
    "labscope",
    "revenue-reconcile",
    "supplymesh",
    "visionforge",
)
GET = {
    "contractops": ("/health", "/catalog", "/benchmark"),
    "datachronos": ("/api/scenarios", "/api/adaptive-benchmark", "/api/benchmark"),
    "dispute-trace": ("/api/evidence",),
    "incident-atlas": ("/api/evidence",),
    "infermesh": ("/api/health", "/api/benchmark", "/api/cpu-probe"),
    "labscope": (
        "/health",
        "/catalog",
        "/api/recorded-llm-v1",
        "/api/recorded-uci-v1",
        "/api/recorded-provenance-v1",
    ),
    "revenue-reconcile": ("/api/cases",),
    "supplymesh": ("/api/v1/case", "/api/v1/health"),
    "visionforge": ("/health", "/catalog", "/release-evidence"),
    "agentproof": (),
}
POST = {
    "contractops": ("/run", "/portfolio", "/delta"),
    "datachronos": ("/api/plan", "/api/run"),
    "dispute-trace": ("/api/analyze",),
    "incident-atlas": ("/api/analyze", "/api/reproduce", "/api/multifault"),
    "infermesh": ("/api/simulate",),
    "labscope": ("/run",),
    "revenue-reconcile": ("/api/analyze",),
    "supplymesh": ("/api/v1/optimize", "/api/v1/review"),
    "visionforge": ("/run",),
    "agentproof": ("/api/run",),
}
STATE = {"datachronos", "supplymesh", "labscope", "visionforge"}
TTL = 120
API_TIMEOUT = 35
MAX_BODY = 2_000_000
MAX_RESULT = 4_000_000
RSS_CAP_KB = int(os.environ.get("RSS_CAP_MIB", "400")) * 1024
AGENT_MODE = os.environ.get("AGENTPROOF_MODE", "sqlite")
assert AGENT_MODE in ("sqlite", "postgres")
CHILD_PORT = 0
STATIC = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css"}
MIMES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
}
LOCK = threading.Lock()
RATE = deque()
IMAGE_RATE = deque()
last = 0
lease_start = 0
child = None
lease = None
folder = None
active = None
peak_kb = 0
MEASURE = {}


def rss(pid):
    try:
        for l in Path(f"/proc/{pid}/status").read_text().splitlines():
            if l.startswith("VmRSS:"):
                return int(l.split()[1])
    except (OSError, ValueError):
        pass
    return 0


def monitor():
    global peak_kb
    while True:
        p = child
        if p and p.poll() is None:
            mem = rss(os.getpid()) + rss(p.pid)
            peak_kb = max(peak_kb, mem)
            if active:
                v = MEASURE.setdefault(
                    active, {"peak_rss_kib": 0, "max_child_cpu_seconds": 0.0, "max_request_wall_seconds": 0.0}
                )
                v["peak_rss_kib"] = max(v["peak_rss_kib"], mem)
                try:
                    t = Path(f"/proc/{p.pid}/stat").read_text().split(") ", 1)[1].split()
                    cpu = (int(t[11]) + int(t[12])) / os.sysconf("SC_CLK_TCK")
                    v["max_child_cpu_seconds"] = max(v["max_child_cpu_seconds"], round(cpu, 3))
                except (OSError, ValueError, IndexError):
                    pass
            if mem > RSS_CAP_KB:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        time.sleep(0.05)


def tidy():
    global child, lease, folder, active
    if child:
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        child.wait(timeout=3)
        child = None
    if folder:
        folder.cleanup()
        folder = None
    lease = None
    active = None


def environment():
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "LANG": "C.UTF-8",
        "HOME": "/tmp",
    }


def spawn(cmd, cwd, stdout=subprocess.DEVNULL):
    return subprocess.Popen(
        [sys.executable, str(HERE / "child_limits.py"), *cmd],
        cwd=cwd,
        env=environment(),
        stdout=stdout,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def launch(slug, session):
    global child, active, lease, folder, last, lease_start, CHILD_PORT
    if child and child.poll() is not None:
        tidy()
    if child and active == slug and lease == session and time.monotonic() - lease_start < 180:
        last = time.monotonic()
        return
    if (
        child
        and active in STATE
        and lease != session
        and time.monotonic() - last < TTL
        and time.monotonic() - lease_start < 180
    ):
        raise Busy()
    tidy()
    folder = tempfile.TemporaryDirectory(prefix="products-guest-")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        CHILD_PORT = sock.getsockname()[1]
    cmd = [sys.executable, "server.py"] + (
        [str(CHILD_PORT)] if slug == "supplymesh" else ["--port", str(CHILD_PORT)]
    )
    if slug in ("labscope", "visionforge"):
        cmd += ["--store", folder.name]
    child = spawn(cmd, ROOT / slug)
    active = slug
    lease = session
    last = time.monotonic()
    lease_start = last
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if child.poll() is not None:
            raise RuntimeError("child unavailable")
        try:
            with socket.create_connection(("127.0.0.1", CHILD_PORT), timeout=0.1):
                return
        except OSError:
            time.sleep(0.03)
    raise TimeoutError()


class Busy(Exception):
    pass


def allowed(slug, path, method):
    if method == "POST":
        return path in POST[slug]
    if path in STATIC or path in GET[slug]:
        return True
    return (
        (slug in ("labscope", "visionforge") and re.fullmatch(r"/runs/[0-9a-f]{64}", path))
        or (slug == "visionforge" and re.fullmatch(r"/image/(heldout|negative)/[0-9]{1,3}\.png", path))
        or (slug == "revenue-reconcile" and re.fullmatch(r"/api/case/[a-z_]{1,50}", path))
    )


def read_static(slug, path):
    if slug == "agentproof":
        if path == "/":
            return (HERE / "agentproof.html").read_text().replace(
                "ENGINE_MODE",
                "native SQLite transaction" if AGENT_MODE == "sqlite" else "embedded PostgreSQL transaction",
            ).encode(), "text/html; charset=utf-8"
        if path == "/app.js":
            return (HERE / "agentproof.js").read_bytes(), "text/javascript; charset=utf-8"
        return None
    name = STATIC[path]
    base = ROOT / slug
    if slug == "supplymesh":
        f = base / name
    else:
        f = base / ("static" if slug in ("contractops", "labscope", "visionforge") else "web") / name
    if not f.is_file():
        return None
    s = f.read_text(encoding="utf8")
    # Only rewrite literal origin-root paths from trusted, selected assets. No user HTML or arbitrary rewriting proxy.
    s = re.sub(
        (
            r"""(['"])(/(?:api/|run(?:s/)?|portfolio|delta|release-evidence|catalog|"""
            r"""benchmark|health|image/|app\.js|style\.css))"""
        ),
        lambda m: m[1] + "/apps/" + slug + m[2],
        s,
    )
    # Shared small-tier restrictions; original source unchanged.
    if slug == "datachronos":
        s = re.sub(r"<option(?:\s[^>]*)?>(?:100000|300000|100,000|300,000)</option>", "", s)
        if path == "/":
            s = s.replace(
                "</body>",
                "<p>Public gateway: only 10,000 events allowed per run; larger original workload"
                " local-only.</p></body>",
            )
    if slug == "infermesh" and path == "/":
        s = s.replace('id="trace" type="file"', 'id="trace" type="file" disabled').replace(
            "</body>",
            "<p>Public gateway: generated synthetic workloads only (file upload disabled).</p></body>",
        )
    if slug == "revenue-reconcile" and path == "/":
        s = s.replace(
            "Inspect or edit bounded source documents", "Inspect original synthetic source documents"
        ).replace("<textarea id=docs", "<textarea readonly id=docs")
    return s.encode(), MIMES[f.suffix]


def strict_json(b):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError("duplicate")
            d[k] = v
        return d

    return json.loads(
        b, object_pairs_hook=unique, parse_constant=lambda v: (_ for _ in ()).throw(ValueError())
    )


def proxy(method, path, body=b""):
    conn = http.client.HTTPConnection("127.0.0.1", CHILD_PORT, timeout=API_TIMEOUT)
    try:
        h = {"Host": f"127.0.0.1:{CHILD_PORT}"}
        if method == "POST":
            h.update(
                {
                    "Content-Type": "application/json",
                    "Content-Length": str(len(body)),
                    "Origin": f"http://127.0.0.1:{CHILD_PORT}",
                }
            )
        conn.request(method, path, body if method == "POST" else None, headers=h)
        r = conn.getresponse()
        if r.getheader("Content-Length") and int(r.getheader("Content-Length")) > MAX_RESULT:
            raise ValueError("response too large")
        data = r.read(MAX_RESULT + 1)
        if len(data) > MAX_RESULT:
            raise ValueError("response too large")
        mime = r.getheader("Content-Type", "application/json").split(";")[0]
        if mime not in ("application/json", "image/png"):
            raise ValueError("invalid upstream MIME")
        return r.status, data, mime
    finally:
        conn.close()


def fixture_only(slug, body, path=None):
    # Do not accept actual customer data for custom trace/document products.
    q = strict_json(body)
    if slug == "revenue-reconcile":
        for name in (
            "exact_single",
            "split_receipts",
            "globally_unique",
            "multi_po_split",
            "partial_delivery",
            "partial_invoice",
            "credit_correction",
            "ambiguous_receipts",
            "ambiguous_po",
            "insufficient_capacity",
            "unknown_reference",
            "cross_currency",
            "wrong_unit",
            "wrong_vendor",
            "credit_wrong_scope",
            "credit_insufficient",
            "credit_excess",
            "receipt_over_po",
            "unbalanced",
            "duplicate",
        ):
            d = json.loads((ROOT / slug / "fixtures/heldout" / f"{name}.json").read_text())
            if q == d:
                return
        raise ValueError("fixture only")
    if slug == "incident-atlas" and path == "/api/multifault":
        if q not in [
            {"case_id": c}
            for c in (
                "chain-masked-failure",
                "multi-route",
                "missing-success-span",
                "healthy-partial",
                "healthy-complete",
            )
        ]:
            raise ValueError("fixture only")
        return
    if slug in ("incident-atlas", "dispute-trace"):
        _, e, _ = proxy("GET", "/api/evidence")
        e = json.loads(e)
        if slug == "incident-atlas" and path == "/api/reproduce":
            if q not in [{"case_id": c["id"]} for c in e["cases"]]:
                raise ValueError("fixture only")
            return
        valid = [
            {"spans": c["spans"], "normal": e["baseline_spans"]} if slug == "incident-atlas" else c["case"]
            for c in e["cases"]
        ]
        if q not in valid:
            raise ValueError("fixture only")
    if slug == "infermesh" and (not isinstance(q, dict) or set(q) != {"seed", "count", "scenario"}):
        raise ValueError("generated workload only")
    if slug == "datachronos" and (not isinstance(q, dict) or q.get("events") != 10000):
        raise ValueError("public max 10k events")
    if slug == "agentproof" and q != {}:
        raise ValueError("fixed fixture only")


def fixed_agentproof():
    global child, peak_kb, active
    tidy()
    active = "agentproof"
    child = spawn(["node", str(HERE / "agentproof-public.mjs"), AGENT_MODE], HERE, stdout=subprocess.PIPE)
    try:
        out, _ = child.communicate(timeout=API_TIMEOUT)
        if child.returncode or len(out) > MAX_RESULT:
            raise RuntimeError("fixture unavailable")
        return 200, out, "application/json"
    finally:
        tidy()


def reap():
    while True:
        time.sleep(2)
        if LOCK.acquire(False):
            try:
                if (
                    child
                    and active
                    and (time.monotonic() - last > TTL or time.monotonic() - lease_start > 180)
                ):
                    tidy()
            finally:
                LOCK.release()


class Server(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    request_queue_size = 8
    gate = threading.BoundedSemaphore(12)

    def process_request(self, request, address):
        if not self.gate.acquire(False):
            try:
                request.sendall(b"HTTP/1.0 503 Busy\r\nContent-Length: 0\r\n\r\n")
            finally:
                self.shutdown_request(request)
            return
        super().process_request(request, address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.gate.release()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def log_message(self, *a):
        pass

    def send(self, status, data, mime="application/json", session=None):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none';script-src 'self' 'unsafe-inline';style-src 'self'"
            " 'unsafe-inline';connect-src 'self';img-src 'self' blob:;object-src 'none';frame-ancestors"
            " 'none';base-uri 'none';form-action 'none'",
        )
        if session:
            self.send_header(
                "Set-Cookie",
                "guest="
                + session
                + "; Path=/apps/; HttpOnly; SameSite=Strict; Max-Age=600"
                + ("; Secure" if self.server.origin.startswith("https:") else ""),
            )
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        self.handle_method("GET")

    def do_POST(self):
        self.handle_method("POST")

    def handle_method(self, method):
        global peak_kb
        if self.headers.get("Host") != self.server.host:
            return self.send(403, {"error": "host"})
        if self.headers.get("Origin") not in (None, self.server.origin):
            return self.send(403, {"error": "origin"})
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send(403, {"error": "origin"})
        if "%" in self.path or ".." in self.path or "?" in self.path or "#" in self.path or "\\" in self.path:
            return self.send(400, {"error": "path"})
        if method == "GET" and self.path == "/health":
            return self.send(
                200,
                {
                    "status": "ok",
                    "products": len(SLUGS),
                    "peak_rss_kib": peak_kb,
                    "rss_cap_mib": RSS_CAP_KB // 1024,
                    "agentproof_guest_mode": AGENT_MODE,
                    "measurements": dict(MEASURE),
                    "scope": "bounded guest sandbox",
                },
            )
        if method == "GET" and self.path == "/":
            b = (
                "<h1>Ten runnable engineering sandboxes</h1><p>Fixed synthetic inputs only; one active"
                " compute session; do not submit real data.</p>"
                + "".join('<p><a href="/apps/' + s + '/">' + s + "</a></p>" for s in SLUGS)
            )
            return self.send(200, b.encode(), "text/html; charset=utf-8")
        m = re.fullmatch(r"/apps/([a-z-]+)(/.*)", self.path)
        if not m or m[1] not in SLUGS:
            return self.send(404, {"error": "not found"})
        slug, path = m.groups()
        if not allowed(slug, path, method):
            return self.send(404, {"error": "not found"})
        # Guest capability is scoped to local anonymous session; no authentication.
        cookie = re.search(r"(?:^|;\s*)guest=([0-9a-f]{48})(?:;|$)", self.headers.get("Cookie", ""))
        session = cookie[1] if cookie else secrets.token_hex(24)
        if method == "GET" and path in STATIC:
            d = read_static(slug, path)
            return (
                self.send(200, *d, session=session if not cookie else None)
                if d
                else self.send(404, {"error": "not found"})
            )
        # These original recorded artifacts are informational GETs; execution POSTs remain live.
        recorded = {
            ("labscope", "/api/recorded-llm-v1"): "recorded/llm-v1.json",
            ("labscope", "/api/recorded-uci-v1"): "recorded/uci-v1.json",
            ("labscope", "/api/recorded-provenance-v1"): "recorded/provenance-v1.json",
            ("infermesh", "/api/benchmark"): "artifacts/benchmark.json",
            ("infermesh", "/api/cpu-probe"): "artifacts/cpu_probe.json",
            ("datachronos", "/api/benchmark"): "artifacts/benchmark.json",
            ("datachronos", "/api/adaptive-benchmark"): "artifacts/adaptive-benchmark.json",
        }
        if method == "GET" and (slug, path) in recorded:
            raw = (ROOT / slug / recorded[(slug, path)]).read_bytes()
            if slug == "labscope":
                try:
                    pins = json.loads((ROOT / slug / "recorded/pins.json").read_text())
                    valid = hashlib.sha256(raw).hexdigest() == pins[path]
                except (OSError, KeyError, ValueError):
                    valid = False
                if not valid:
                    return self.send(409, {"error": "recorded evidence digest mismatch"})
            if len(raw) > MAX_RESULT:
                return self.send(413, {"error": "response limit"})
            return self.send(200, raw, session=session if not cookie else None)
        body = b""
        if method == "POST":
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                return self.send(400, {"error": "encoding"})
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.send(415, {"error": "json"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self.send(400, {"error": "length"})
            if not 1 <= n <= MAX_BODY:
                return self.send(413, {"error": "request limit"})
            try:
                body = self.rfile.read(n)
            except (TimeoutError, OSError):
                return self.send(408, {"error": "request timeout"})
            if len(body) != n:
                return self.send(400, {"error": "truncated"})
        if not LOCK.acquire(timeout=3 if method == "GET" else 0):
            return self.send(429, {"error": "compute busy; retry"})
        try:
            t = time.monotonic()
            q, limit = (
                (IMAGE_RATE, 240)
                if slug == "visionforge" and method == "GET" and path.startswith("/image/")
                else (RATE, 60)
            )
            while q and q[0] < t - 60:
                q.popleft()
            if len(q) >= limit:
                return self.send(429, {"error": "global workload limit"})
            q.append(t)
            if slug == "agentproof":
                if AGENT_MODE == "postgres" and RSS_CAP_KB < 800 * 1024:
                    return self.send(
                        503,
                        {
                            "error": (
                                "AgentProof requires >=1 GiB hosting tier; this memory budget is not"
                                " sufficient"
                            )
                        },
                    )
                if (
                    child
                    and active in STATE
                    and lease != session
                    and time.monotonic() - last < TTL
                    and time.monotonic() - lease_start < 180
                ):
                    raise Busy()
                fixture_only(slug, body)
                status, out, mime = fixed_agentproof()
            else:
                launch(slug, session)
                if method == "POST":
                    fixture_only(slug, body, path)
                if slug == "datachronos" and path == "/api/scenarios":
                    status, out, mime = proxy(method, path)
                    v = json.loads(out)
                    v["sizes"] = [10000]
                    out = json.dumps(v).encode()
                else:
                    status, out, mime = proxy(method, path, body)
                # Stateless child doesn't need to retain state; kill to release memory.
                if slug not in STATE:
                    tidy()
            return self.send(status, out, mime, session=session if not cookie else None)
        except Busy:
            return self.send(429, {"error": "other guest has active synthetic session; retry after 120s"})
        except ValueError:
            return self.send(400, {"error": "approved synthetic fixture or request limit required"})
        except Exception:
            tidy()
            return self.send(503, {"error": "bounded engine unavailable or timeout"})
        finally:
            if slug in SLUGS and "t" in locals():
                v = MEASURE.setdefault(
                    slug, {"peak_rss_kib": 0, "max_child_cpu_seconds": 0.0, "max_request_wall_seconds": 0.0}
                )
                v["max_request_wall_seconds"] = max(
                    v["max_request_wall_seconds"], round(time.monotonic() - t, 3)
                )
            LOCK.release()


def start(port=8080, host="127.0.0.1", origin=None):
    s = Server((host, port), Handler)
    origin = origin or f"http://127.0.0.1:{s.server_port}"
    p = urlsplit(origin)
    if p.scheme not in ("http", "https") or not p.netloc or p.path or p.query or p.fragment:
        raise ValueError("invalid public origin")
    s.origin = origin
    s.host = p.netloc
    return s


if __name__ == "__main__":
    threading.Thread(target=monitor, daemon=True).start()
    threading.Thread(target=reap, daemon=True).start()
    port = int(os.environ.get("PORT", "8080"))
    s = start(port, os.environ.get("BIND", "127.0.0.1"), os.environ.get("PUBLIC_ORIGIN"))
    print("Guest gateway", s.origin, flush=True)

    def shutdown_signal(*_):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, shutdown_signal)
    signal.signal(signal.SIGINT, shutdown_signal)
    try:
        s.serve_forever()
    finally:
        tidy()
        s.server_close()
