"""Actual local HTTP round trips on fictional data only."""

import json, socket, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

sock = socket.socket()
sock.bind(('127.0.0.1', 0))
port = sock.getsockname()[1]
sock.close()
url = f'http://127.0.0.1:{port}'
proc = subprocess.Popen(
    [sys.executable, 'server.py', '--port', str(port)],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)


def post(path, spec):
    data = json.dumps(spec).encode() if not isinstance(spec, bytes) else spec
    request = urllib.request.Request(
        url + path, data=data, headers={'Content-Type': 'application/json'}
    )
    try:
        r = urllib.request.urlopen(request, timeout=25)
    except urllib.error.HTTPError as exc:
        r = exc
    with r:
        return r.status, json.load(r)


def check(label, result, status):
    assert result[0] == status, (label, result[0], result[1])
    print(label, status, flush=True)
    return result[1]


try:
    for _ in range(100):
        try:
            urllib.request.urlopen(url, timeout=0.4).close()
            break
        except OSError:
            time.sleep(0.05)
    spec = {'scenario': 'late', 'events': 10000, 'strategy': 'static'}
    for label, bad in [
        ('malformed JSON', b'{'),
        ('wrong size', dict(spec, events=True)),
        ('unknown scenario', dict(spec, scenario='not-supported')),
        ('unexpected field', dict(spec, note='fictional')),
        ('unsupported strategy', dict(spec, strategy='automatic')),
        (
            'duplicate field',
            b'{"scenario":"late","scenario":"move","events":10000,"strategy":"static"}',
        ),
    ]:
        check(label, post('/api/plan', bad), 400)
    plan = check('human prepares late correction', post('/api/plan', spec), 200)
    token = plan['plan_id']
    check('not acknowledged', post('/api/run', dict(spec, plan_id=token, acknowledged=False)), 400)
    out = check(
        'acknowledged exact correction',
        post('/api/run', dict(spec, plan_id=token, acknowledged=True)),
        200,
    )
    assert out['historical_snapshot_unchanged'] and out['runs'][0]['equal']
    check(
        'double-click/replay consumed',
        post('/api/run', dict(spec, plan_id=token, acknowledged=True)),
        409,
    )
    plan = check(
        'human prepares new boundary correction',
        post('/api/plan', dict(spec, scenario='boundary')),
        200,
    )
    check(
        'changed selection invalidates reviewed scope',
        post('/api/run', dict(spec, plan_id=plan['plan_id'], acknowledged=True)),
        409,
    )
    plan = check(
        'human re-prepares boundary correction',
        post('/api/plan', dict(spec, scenario='boundary')),
        200,
    )
    out = check(
        'correct new boundary scope',
        post(
            '/api/run', dict(spec, scenario='boundary', plan_id=plan['plan_id'], acknowledged=True)
        ),
        200,
    )
    assert (
        out['historical_snapshot_unchanged']
        and out['runs'][0]['equal']
        and out['runs'][0]['affected_count7'] == 1
        and out['runs'][0]['affected_amount30'] == 1
    )
    print(
        'PASS HTTP synthetic workflow, single-use plan, rejected malformed/changed request and corrected scope'
    )
finally:
    proc.terminate()
    proc.wait(timeout=5)
