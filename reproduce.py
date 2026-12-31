"""Run offline local unit and semantic integration suites; no staging or production writes."""

import os, sys, subprocess, socket, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = dict(
    os.environ,
    PYTHONPATH='.',
    PYTHONDONTWRITEBYTECODE='1',
    OPENBLAS_NUM_THREADS='1',
    OMP_NUM_THREADS='1',
    MKL_NUM_THREADS='1',
)


def run(label, args, where):
    print('\n=== ' + label + ' ===', flush=True)
    r = subprocess.run(args, cwd=BASE / where, env=ENV)
    if r.returncode:
        raise SystemExit(f'FAIL {label} ({r.returncode})')
    print('PASS SUITE ' + label, flush=True)


def py(label, path, *a):
    run(label, [sys.executable, *a], path)


for slug in ('contractops', 'dispute-trace', 'incident-atlas', 'revenue-reconcile'):
    py(slug, 'products-stage/' + slug, '-m', 'unittest', 'discover', '-s', 'tests', '-v')
for file in ('tests.py', 'adaptive_tests.py'):
    py('datachronos ' + file, 'products-stage/datachronos', file)


def check_gateway(label, script):
    # Each suite starts with its own guest lease and empty in-memory state.
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    host = 'products-host-stage'
    env = dict(ENV, PORT=str(port), BIND='127.0.0.1', PUBLIC_ORIGIN=url, RSS_CAP_MIB='400')
    process = subprocess.Popen([sys.executable, 'gateway.py'], cwd=BASE / host, env=env)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise SystemExit(f'Gateway stopped before {label}')
            try:
                with urllib.request.urlopen(url + '/health', timeout=0.3):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            raise SystemExit(f'Gateway did not start for {label}')
        py(label, host, script, url)
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


check_gateway('five retained actual HTTP semantics', 'tests/e2e.py')
check_gateway('Incident Atlas V2', 'tests/v2.py')
print('ALL CORE SUITES PASSED', flush=True)
