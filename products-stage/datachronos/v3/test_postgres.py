"""Native local PostgreSQL tests; no third party target."""

import concurrent.futures as cf
import json, os, pathlib, subprocess, sys, time, collections

HERE = pathlib.Path(__file__).resolve().parent
PSQL = os.environ['PSQL']
PORT = os.environ['PGPORT']
DB = 'postgres'


def run(sql, fail=None, role='chronos_owner'):
    cp = subprocess.run(
        [
            PSQL,
            '-X',
            '-h',
            '127.0.0.1',
            '-p',
            PORT,
            '-U',
            role,
            '-d',
            DB,
            '-v',
            'ON_ERROR_STOP=1',
            '-qAt',
            '-c',
            sql,
        ],
        text=True,
        capture_output=True,
        timeout=20,
    )
    if fail:
        assert cp.returncode and fail in cp.stderr, (sql[:100], cp.stderr, cp.stdout)
        return cp.stderr
    assert cp.returncode == 0, (sql[:160], cp.stderr)
    return cp.stdout.strip()


def lit(x):
    return "'" + str(x).replace("'", "''") + "'"


def apply(key, parent, known, events, treatment='SYNTHETIC_RESTATEMENT'):
    return f"SELECT portfolio_v3_chronos.apply_batch({lit(key)},{parent},{lit(known)}::timestamptz,{lit(json.dumps(events,separators=(',',':')))}::jsonb,{lit(treatment)});"


def rec(id, amount=3000, account=None, date='2025-12-15', op='insert'):
    return dict(
        event_id=id,
        op=op,
        account=account or 'DG Road Transport Group',
        effective_on=date,
        amount_pence=amount,
    )


def query(view):
    return json.loads(run(f"SELECT public.portfolio_v3_chronos_demo('{view}');"))


def head():
    return int(run('SELECT version FROM portfolio_v3_chronos.head;'))


def fold(rows, events):
    data = {x['event_id']: x.copy() for x in rows}
    for x in events:
        if x['op'] == 'delete':
            data.pop(x['event_id'])
        else:
            data[x['event_id']] = x.copy()
    daily = collections.defaultdict(lambda: [0, 0])
    for v in data.values():
        d = daily[v['effective_on']]
        d[0] += 1
        d[1] += v['amount_pence']
    return len(data), sum(x['amount_pence'] for x in data.values()), dict(daily)


def compare(out, folded):
    n, total, daily = folded
    s = out['summary']
    assert (s['events'], int(s['amount_pence'])) == (n, total)
    assert {
        x['effective_on']: [x['events'], int(x['amount_pence'])] for x in s['daily_totals']
    } == daily
    return {'events': n, 'amount_pence': str(total), 'days': len(daily)}


def main():
    fixture = json.loads((HERE / 'curated.json').read_text())
    events = json.loads((HERE / 'synthetic-corrections.json').read_text())
    before = query('baseline')
    after = query('corrected')
    assert before['version'] == 0 and after['version'] == 1
    assert (
        run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE version=1 AND supersedes_version=0;"
        )
        == '3'
    )
    assert (
        run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE version=1 AND event_id='synthetic-late-one' AND supersedes_version IS NULL;"
        )
        == '1'
    )
    a = compare(before, fold(fixture['rows'], []))
    b = compare(after, fold(fixture['rows'], events))
    assert all(x['result'] == 'PASS' for x in after['audit'])
    baseline0 = run("SELECT count(*),sum(amount_pence) FROM portfolio_v3_chronos.source_row;")
    run(
        apply(
            'closed-period-test',
            1,
            '2026-05-02T00:00:00Z',
            [rec('synthetic-closed')],
            treatment='DENY_CLOSED_PERIOD',
        ),
        fail='closed period',
    )
    assert (
        head() == 1
        and run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE event_id='synthetic-closed';"
        )
        == '0'
    )
    # Historical effective/time query: late changes never warp the baseline published snapshot.
    expected = fold(fixture['rows'], [])[2]
    day = '2025-12-15'
    sum_before = sum(x[1] for k, x in expected.items() if k <= day)
    assert (
        int(
            run(
                f"SELECT coalesce(sum(amount_pence),0)::bigint FROM portfolio_v3_chronos.full_rebuild('2026-04-30T00:00:00Z','{day}');"
            )
        )
        == sum_before
    )
    # Read/write boundary: RPC service role only; no direct private schema access.
    assert (
        json.loads(
            run("SET ROLE service_role; SELECT public.portfolio_v3_chronos_demo('corrected');")
        )['version']
        == 1
    )
    run(
        "SET ROLE anon; SELECT public.portfolio_v3_chronos_demo('baseline');",
        fail='permission denied',
    )
    run(
        "SET ROLE authenticated; SELECT public.portfolio_v3_chronos_demo('baseline');",
        fail='permission denied',
    )
    run(
        "SET ROLE service_role; SELECT * FROM portfolio_v3_chronos.source_row;",
        fail='permission denied',
    )
    run(
        "SET ROLE service_role; UPDATE portfolio_v3_chronos.head SET version=0;",
        fail='permission denied',
    )
    run("SELECT public.portfolio_v3_chronos_demo('anything');", fail='unknown curated view')
    # Two processes issue exact same idempotency request concurrently. Only one event revision.
    req = apply('test-duplicate-001', 1, '2026-05-02T00:00:00Z', [rec('synthetic-concurrency')])
    t = time.monotonic()
    with cf.ThreadPoolExecutor(8) as ex:
        results = list(ex.map(lambda _: json.loads(run(req)), range(8)))
    idem_ms = round((time.monotonic() - t) * 1000, 2)
    assert sum(x['status'] == 'IDEMPOTENT_REPLAY' for x in results) == 7 and head() == 2
    assert (
        run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE event_id='synthetic-concurrency';"
        )
        == '1'
    )
    run(
        apply(
            'test-duplicate-001', 1, '2026-05-02T00:00:00Z', [rec('synthetic-concurrency', 4000)]
        ),
        fail='idempotency conflict',
    )
    # Concurrent stale parents: one new write commits; other fails, no partial row.
    requests = [
        apply('test-distinct-001', 2, '2026-05-03T00:00:00Z', [rec('synthetic-distinct-one')]),
        apply('test-distinct-002', 2, '2026-05-03T00:00:00Z', [rec('synthetic-distinct-two')]),
    ]

    def concurrent(sql):
        try:
            return json.loads(run(sql))['status']
        except AssertionError as exc:
            assert 'stale parent' in str(exc)
            return 'STALE_PARENT'

    with cf.ThreadPoolExecutor(2) as ex:
        results2 = list(ex.map(concurrent, requests))
    assert sorted(results2) == ['PENDING_INDEPENDENT_AUDIT', 'STALE_PARENT'] and head() == 3
    # Inject an invalid second item after a valid first one, force transaction rollback.
    bad = rec('synthetic-bad')
    bad['amount_pence'] = 'not-a-number'
    run(
        apply('test-rollback-001', 3, '2026-05-04T00:00:00Z', [rec('synthetic-no-leak'), bad]),
        fail='typed correction required',
    )
    assert (
        head() == 3
        and run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE event_id='synthetic-no-leak';"
        )
        == '0'
    )
    assert (
        run(
            "SELECT count(*) FROM portfolio_v3_chronos.batch WHERE request_key='test-rollback-001';"
        )
        == '0'
    )
    # Explicit aborted transaction after function returned.
    run(
        'BEGIN; '
        + apply('test-aborted-001', 3, '2026-05-05T00:00:00Z', [rec('synthetic-aborted')])
        + ' ROLLBACK;'
    )
    assert (
        head() == 3
        and run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE event_id='synthetic-aborted';"
        )
        == '0'
    )
    # Full audit after concurrency verifies balances and digests; deliberate corruption fails audit and freezes writes.
    passed = json.loads(run('SELECT portfolio_v3_chronos.audit_head();'))
    assert (
        passed['status'] == 'PASS'
        and passed['mismatched_keys'] == 0
        and passed['incorrect_digests'] == 0
    )
    assert (
        run("SELECT count(*),sum(amount_pence) FROM portfolio_v3_chronos.source_row;") == baseline0
    )
    assert compare(query('baseline'), fold(fixture['rows'], [])) == a
    assert compare(query('corrected'), fold(fixture['rows'], events)) == b
    run(
        "UPDATE portfolio_v3_chronos.daily_balance SET amount_pence=amount_pence+1 WHERE (account,effective_on)=(SELECT account,effective_on FROM portfolio_v3_chronos.daily_balance ORDER BY account,effective_on LIMIT 1);"
    )
    mismatch = json.loads(run('SELECT portfolio_v3_chronos.audit_head();'))
    assert (
        mismatch['status'] == 'FAIL'
        and mismatch['mismatched_keys'] == 1
        and mismatch['incorrect_digests'] == 1
    )
    run(
        apply('test-frozen-001', 3, '2026-05-06T00:00:00Z', [rec('synthetic-frozen')]),
        fail='failed audit',
    )
    run(
        "UPDATE portfolio_v3_chronos.revision SET amount_pence=0 WHERE event_id='dft-row-2' AND version=0;",
        fail='immutable ledger row',
    )
    report = {
        'db': run('SELECT version();'),
        'source': fixture['manifest'],
        'baseline': a,
        'corrected': b,
        'independent_python_fold': 'PASS',
        'native_idempotency_workers': 8,
        'native_idempotency_replays': 7,
        'native_idempotency_elapsed_ms': idem_ms,
        'concurrent_stale_parent_results': results2,
        'rollback_no_partial_revision_or_batch': 'PASS',
        'explicit_rollback': 'PASS',
        'private_role_boundary_checks': 6,
        'on_demand_audit': passed,
        'corruption_detection': mismatch,
        'audit_freeze': 'PASS',
        'immutable_revision': 'PASS',
        'historical_as_of': 'PASS',
        'closed_period_default_denial': 'PASS',
        'scope': 'Disposable local PostgreSQL, curated public source plus clearly synthetic overlay. Not hosted.',
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
