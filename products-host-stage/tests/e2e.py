import json, urllib.request, urllib.error, http.cookiejar, sys, time, os, hashlib

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8080'
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(path, obj=None, code=200, headers=None, client=op):
    b = None if obj is None else json.dumps(obj, separators=(',', ':')).encode()
    hdr = {'Origin': base}
    hdr.update(headers or {})
    if b is not None:
        hdr['Content-Type'] = 'application/json'
    req = urllib.request.Request(base + path, data=b, headers=hdr)
    try:
        r = client.open(req, timeout=50)
    except urllib.error.HTTPError as e:
        r = e
    d = r.read()
    assert r.status == code, (path, r.status, d[:400])
    return json.loads(d) if r.headers.get_content_type() == 'application/json' else d


def get(s, p):
    return call('/apps/' + s + p)


def post(s, p, b, code=200):
    return call('/apps/' + s + p, b, code)


def main():
    for s in ['contractops', 'datachronos', 'dispute-trace', 'incident-atlas', 'revenue-reconcile']:
        assert b'<html' in get(s, '/').lower(), s
    print('PASS five retained route UIs', flush=True)
    c = get('contractops', '/catalog')
    assert 'partial' in c['contracts']
    dates = {'valid_at': '2026-12-28', 'known_at': '2026-12-28', 'as_of': '2026-12-28'}
    r = post('contractops', '/run', {'contract': 'partial', **dates})
    assert (
        r['decision'] == 'REVIEW UPCOMING'
        and r['notice_deadline'] == '2026-12-31'
        and r['days_to_notice'] == 3
        and r['renewal'] == '2027-03-31'
        and r['owner'] == 'Procurement'
    )
    f = r['fields']
    assert (
        f['notice']['document'] == 'partial-amend'
        and f['notice']['value'] == '90 calendar days'
        and f['owner']['document'] == 'partial-base'
        and f['renewal']['document'] == 'partial-base'
        and len(r['citations']) == 3
    )
    for x in r['citations']:
        assert (
            x['source_text'][x['start'] : x['end']] == x['excerpt']
            and hashlib.sha256(x['source_text'].encode()).hexdigest() == x['source_sha256']
        )
    hidden = post('contractops', '/run', {'contract': 'hidden', **dates})
    assert hidden['decision'] == 'REVIEW' and not hidden['citations']
    print(
        'PASS contractops semantic deadline, complete amendment ancestry, 3 exact citations, hidden hold',
        flush=True,
    )
    d = get('datachronos', '/api/scenarios')
    p = {'scenario': d['scenarios'][1], 'events': 10000, 'strategy': 'static'}
    a = post('datachronos', '/api/plan', p)
    print('datachronos plan keys', a.keys(), flush=True)
    pid = a.get('plan_id') or a.get('planId')
    assert pid
    # other guest must not access or disrupt active lease
    other = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )
    call(
        '/apps/datachronos/api/run', {**p, 'plan_id': pid, 'acknowledged': True}, 429, client=other
    )
    r = post('datachronos', '/api/run', {**p, 'plan_id': pid, 'acknowledged': True})
    assert (
        r['historical_snapshot_unchanged']
        and r['events_initial'] == 10000
        and all(x['equal'] and x['feature_sha256'] == x['oracle_sha256'] for x in r['runs'])
    )
    print('PASS datachronos + session isolation', flush=True)
    for s in ['dispute-trace', 'incident-atlas']:
        e = get(s, '/api/evidence')
        c = e['cases'][0]
        payload = (
            c['case']
            if s == 'dispute-trace'
            else {'spans': c['spans'], 'normal': e['baseline_spans']}
        )
        r = post(s, '/api/analyze', payload)
        if s == 'dispute-trace':
            assert (
                r['state'] == c['expected'] == 'CUSTOMER_CONFIRMED'
                and r['review'] == 'EVIDENCE_SUPPORTS_RECORDED_RESOLUTION'
                and len(r['evidence']) > 0
            )
        else:
            assert (
                r['selected'] == c['truth'] == 'ledger-db'
                and r['status'] == 'HYPOTHESIS'
                and r['span_count'] == len(c['spans'])
            )
        post(s, '/api/analyze', {}, 400)
        print('PASS', s, flush=True)
        if s == 'incident-atlas':
            r = post(s, '/api/reproduce', {'case_id': 'holdout-db'})
            assert (
                r['status'] == 'REPRODUCED_LOCAL_FIXTURE'
                and r['minimal_spans'] < r['original_spans']
                and r['repaired_status'] == 'NO_ERROR_OBSERVED'
            )
            print('PASS Incident Atlas bounded replay', flush=True)
    d = get('revenue-reconcile', '/api/case/split_receipts')
    a = post('revenue-reconcile', '/api/analyze', d)
    assert (
        a['exact']['status'] == 'PROPOSE_REVIEW'
        and a['exact']['allocation'] == {'INV-01/L1': {'GR-01/L1': 4, 'GR-02/L1': 6}}
        and a['exact']['review_packet'][0]['net_cents'] == 1250
        and a['exact']['external_effects'] == 0
    )
    post('revenue-reconcile', '/api/analyze', {'documents': []}, 400)
    print('PASS revenue-reconcile', flush=True)
    for s in ['agentproof', 'infermesh', 'labscope', 'supplymesh', 'visionforge']:
        call('/apps/' + s + '/', code=404)
        call('/apps/' + s + '/run', {}, 404)
    assert call('/health')['products'] == 5
    print('PASS retired routes unavailable in pruned gateway', flush=True)
    for p in [
        '/apps/unknown/',
        '/apps/revenue-reconcile/run',
        '/apps/agentproof/agentproof/issue',
        '/apps/revenue-reconcile/../../README.md',
        '/apps/visionforge/%2e%2e/secret',
    ]:
        call(p, code=400 if '..' in p or '%' in p else 404)
    call('/apps/revenue-reconcile/api/cases', code=403, headers={'Origin': 'https://bad.invalid'})
    call('/health', code=403, headers={'Host': 'bad.invalid'})
    print('PASS route traversal / origin / host denials', flush=True)
    print('HEALTH', call('/health'), flush=True)


if __name__ == '__main__':
    main()
