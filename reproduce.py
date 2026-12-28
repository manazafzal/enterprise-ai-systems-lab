"""Run offline local unit and semantic integration suites; no staging or production writes."""

import os, sys, subprocess, socket, time, urllib.request, json
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = dict(
    os.environ,
    PYTHONPATH=".",
    PYTHONDONTWRITEBYTECODE="1",
    OPENBLAS_NUM_THREADS="1",
    OMP_NUM_THREADS="1",
    MKL_NUM_THREADS="1",
)


def run(label, args, where):
    print("\n=== " + label + " ===", flush=True)
    r = subprocess.run(args, cwd=BASE / where, env=ENV)
    if r.returncode:
        raise SystemExit(f"FAIL {label} ({r.returncode})")
    print("PASS SUITE " + label, flush=True)


def py(label, path, *a):
    run(label, [sys.executable, *a], path)


for slug in (
    "contractops",
    "dispute-trace",
    "incident-atlas",
    "infermesh",
    "labscope",
    "revenue-reconcile",
    "supplymesh",
    "visionforge",
):
    py(slug, "products-stage/" + slug, "-m", "unittest", "discover", "-s", "tests", "-v")
for file in ("tests.py", "adaptive_tests.py"):
    py("datachronos " + file, "products-stage/datachronos", file)
run("agentproof full tests", ["npm", "test"], "products-stage/agentproof")
run("controlplane original PGlite", ["npm", "test"], "controlplane-db-stage")
run("controlplane reviewed bridge PGlite", ["node", "tests/run-gateway-pglite.mjs"], "controlplane-db-stage")
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
p = subprocess.Popen(
    [sys.executable, "gateway.py"],
    cwd=BASE / "products-host-stage",
    env=dict(
        ENV, PORT=str(port), BIND="127.0.0.1", PUBLIC_ORIGIN=url, AGENTPROOF_MODE="sqlite", RSS_CAP_MIB="400"
    ),
)
try:
    for _ in range(100):
        try:
            with urllib.request.urlopen(url + "/health", timeout=0.3):
                break
        except OSError:
            time.sleep(0.05)
    else:
        raise SystemExit("gateway did not start")
    py("all ten actual HTTP semantics", "products-host-stage", "tests/e2e.py", url)
finally:
    p.terminate()
    p.wait(timeout=10)
print("\nALL CORE SUITES PASSED", flush=True)
