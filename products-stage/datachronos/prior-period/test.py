import os, subprocess, json, concurrent.futures

cmd = [
    os.environ['PSQL'],
    '-X',
    '-h',
    '127.0.0.1',
    '-p',
    os.environ['PGPORT'],
    '-U',
    'chronos_owner',
    '-d',
    'postgres',
    '-At',
    '-v',
    'ON_ERROR_STOP=1',
]
schema = 'portfolio_v3_chronos_adjustment'


def sql(q, error=None):
    p = subprocess.run(cmd + ['-c', q], capture_output=True, text=True)
    if error:
        assert p.returncode and error in p.stderr, (q, p.stderr)
    else:
        assert not p.returncode, (q, p.stderr)
    return p.stdout.strip()


def apply(
    key='adjust-001',
    parent=0,
    ref='fixture-1',
    day='2026-01-02',
    known='2026-01-03T00:00:00Z',
    cur='GBP',
    delta=-12345,
):
    return f"SELECT {schema}.apply_adjustment('{key}',{parent},'{ref}','{day}','{known}','{cur}',{delta})"


def balance(t, k):
    return sql(
        f"SELECT coalesce(jsonb_agg(to_jsonb(x)), '[]') FROM {schema}.as_of('{t}','{k}T00:00:00Z') x"
    )


def state():
    return sql(
        f"SELECT (SELECT version FROM {schema}.head)||'|'||(SELECT count(*) FROM {schema}.adjustment)||'|'||(SELECT count(*) FROM {schema}.posting)||'|'||(SELECT count(*) FROM {schema}.outbox)"
    )


old = balance('2025-12-31', '2026-03-01')
assert state() == '0|0|0|0'
sql(apply(day='2025-12-31'), 'sealed or invalid')
sql(apply(cur='AUD'), 'invalid typed')
sql(apply(day='2026-01-02', known='2026-01-01T10:00Z'), 'sealed or invalid')
sql(apply(ref='fixture-3', day='2026-01-10', known='2026-02-03T00:00Z'), 'sealed or invalid')
assert state() == '0|0|0|0'
sql('BEGIN;' + apply() + ';ROLLBACK;')
assert state() == '0|0|0|0'
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    results = list(ex.map(lambda _: json.loads(sql(apply())), range(8)))
assert sum(x['status'] == 'POSTED_SYNTHETIC' for x in results) == 1
assert sum(x['status'] == 'IDEMPOTENT_REPLAY' for x in results) == 7
assert state() == '1|1|2|1'
sql(apply(delta=-999), 'idempotency conflict')
sql(apply(key='adjust-002', ref='fixture-2'), 'stale parent')
assert balance('2025-12-31', '2026-03-01') == old
assert balance('2026-01-31', '2026-01-02') == old
new = json.loads(balance('2026-01-31', '2026-01-03'))
assert {r['account_id']: r['amount_minor'] for r in new} == {
    'expense-travel': 127655,
    'clearing-travel': -127655,
}, new
assert sum(r['amount_minor'] for r in new) == 0
assert (
    sql(
        f"SELECT adjusts_day||'|'||effective_on||'|'||currency||'|'||delta_minor FROM {schema}.adjustment"
    )
    == '2025-12-12|2026-01-02|GBP|-12345'
)
sql(apply(key='adjust-003', parent=1, known='2026-01-04T00:00Z'), 'original already adjusted')
sql(f"UPDATE {schema}.adjustment SET delta_minor=1", 'immutable journal')
sql(f"DELETE FROM {schema}.outbox", 'immutable journal')
sql(f"SET ROLE service_role;SELECT * FROM {schema}.adjustment", 'permission denied')
sql(f"SET ROLE anon;" + apply(), 'permission denied')
# Force a database-side failure exactly at outbox creation; rollback must leave no partial posting.
sql(
    f"""CREATE FUNCTION {schema}.test_outbox_failure() RETURNS trigger LANGUAGE plpgsql AS $$BEGIN RAISE EXCEPTION 'injected outbox failure';END$$;CREATE TRIGGER fail_outbox BEFORE INSERT ON {schema}.outbox FOR EACH ROW EXECUTE FUNCTION {schema}.test_outbox_failure()"""
)
sql(
    apply(key='adjust-004', parent=1, ref='fixture-2', known='2026-01-04T00:00Z', delta=99),
    'injected outbox failure',
)
assert state() == '1|1|2|1'
sql(f"DROP TRIGGER fail_outbox ON {schema}.outbox;DROP FUNCTION {schema}.test_outbox_failure()")
assert (
    json.loads(
        sql(apply(key='adjust-004', parent=1, ref='fixture-2', known='2026-01-04T00:00Z', delta=99))
    )['status']
    == 'POSTED_SYNTHETIC'
)
assert state() == '2|2|4|2'
assert (
    sql(
        f"SELECT count(*) FROM (SELECT version,sum(amount_minor) FROM {schema}.posting GROUP BY version HAVING sum(amount_minor)<>0) q"
    )
    == '0'
)
assert balance('2025-12-31', '2026-03-01') == old
print(
    json.dumps(
        {
            'status': 'PASS',
            'concurrency': {'committed': 1, 'idempotent_replays': 7},
            'rollback': 'no partial header, postings, outbox or head; retry succeeded',
            'prior_period': json.loads(old),
            'after_adjustment': new,
            'as_of_known_before': 'unchanged',
            'duplicate_changed_payload': 'rejected',
            'stale': 'rejected',
            'sealed_date_currency': 'rejected',
            'immutability': 'verified',
            'privileges': 'service_role and anon denied',
            'final_state': state(),
        },
        indent=2,
    )
)
