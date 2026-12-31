import sys, json, urllib.request, urllib.error, http.cookiejar, hashlib

base = sys.argv[1]
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(p, body=None, status=200):
    req = urllib.request.Request(
        base + p,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type': 'application/json', 'Origin': base},
    )
    try:
        r = client.open(req, timeout=50)
    except urllib.error.HTTPError as e:
        r = e
    raw = r.read()
    assert r.status == status, (p, r.status, raw[:300])
    return json.loads(raw)


def post(case):
    return call('/apps/incident-atlas/api/multifault', {'case_id': case})


r = post('chain-masked-failure')
assert (
    r['status'] == 'REPRODUCED_INTERVENTION_SET'
    and r['baseline']['leaf'] == ['identity']
    and r['minimal_repairs'] == [['catalog', 'dispatch', 'identity']]
)
r = post('multi-route')
assert set(r['minimal_repairs'][0]) == {'ledger-db', 'inventory'}
for case in ['missing-success-span', 'healthy-partial']:
    assert post(case)['status'] == 'REVIEW'
assert post('healthy-complete')['status'] == 'NO_FAILURE_OBSERVED'
for req in [
    {'case_id': 'unknown'},
    {'case_id': 'chain-masked-failure', 'substitutions': ['external']},
    {'spans': []},
]:
    call('/apps/incident-atlas/api/multifault', req, 400)
print('PASS V2 full repair/partial capture/unknown fixture and denial of arbitrary action')
print('HEALTH', call('/health'))
