"""Native DataChronos scenario campaign; use ONLY the disposable runner.

One case is one distinct business workflow or rejected request, with an
independent Python ledger fold and at least one historical dual-time check.
No people, private data, hosted writes, or simulated human participation.
"""

import argparse
import collections
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import pathlib
import random
import sys
import time

import psycopg
from psycopg.types.json import Jsonb

HERE = pathlib.Path(__file__).resolve().parent
SEED = 20261230
ROUNDS = 40
SCHEMA = 'portfolio_v3_chronos.'
FAMILIES = (
    'late-invoice',
    'zero-adjustment',
    'credit-note',
    'first-day',
    'last-day',
    'account-transfer',
    'date-correction',
    'sign-reversal',
    'void-invoice',
    'paired-offset',
    'multi-item-import',
    'exact-retry',
    'valid-key-different-payload',
    'old-parent',
    'closed-period',
    'unknown-account',
    'impossible-calendar-day',
    'fractional-minor-unit',
    'text-minor-unit',
    'amount-limit',
    'duplicate-id',
    'missing-id',
    'void-missing-invoice',
    'unknown-field',
    'reused-retired-identity',
    'mixed-valid-invalid-import',
    'equal-recorded-time',
    'backdated-record-time',
    'positive-infinity-record-time',
    'negative-infinity-record-time',
)
TREATMENT = 'SYNTHETIC_RESTATEMENT'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def rows_of(model, day='2025-12-31'):
    folded = collections.defaultdict(lambda: [0, 0])
    for r in model.values():
        if r['effective_on'] <= day:
            v = folded[r['account'], r['effective_on']]
            v[0] += 1
            v[1] += r['amount_pence']
    return sorted((a, d, *v) for (a, d), v in folded.items())


def actual_rows(conn, query, params=()):
    return sorted((a, d.isoformat(), n, int(m)) for a, d, n, m in conn.execute(query, params))


def full(conn, known, day):
    return actual_rows(
        conn, 'SELECT * FROM ' + SCHEMA + 'full_rebuild(%s::timestamptz,%s::date)', (known, day)
    )


def daily(conn):
    return actual_rows(
        conn,
        'SELECT account,effective_on,event_count,amount_pence FROM ' + SCHEMA + 'daily_balance',
    )


def state_counts(conn):
    return tuple(
        conn.execute(
            'SELECT (SELECT version FROM ' + SCHEMA + 'head),'
            '(SELECT count(*) FROM ' + SCHEMA + 'batch),'
            '(SELECT count(*) FROM ' + SCHEMA + 'revision),'
            '(SELECT count(*) FROM ' + SCHEMA + 'account_digest)'
        ).fetchone()
    )


def invoke(conn, req):
    return conn.execute(
        'SELECT ' + SCHEMA + 'apply_batch(%s,%s,%s::timestamptz,%s,%s)',
        (req['key'], req['parent'], req['recorded'], Jsonb(req['events']), req['treatment']),
    ).fetchone()[0]


def fold(model, events):
    updated = model.copy()
    for ev in events:
        if ev['op'] == 'delete':
            del updated[ev['event_id']]
        else:
            updated[ev['event_id']] = ev.copy()
    return updated


def head_audit(conn, version):
    out = conn.execute('SELECT ' + SCHEMA + 'audit_head()').fetchone()[0]
    if out != {'version': version, 'mismatched_keys': 0, 'incorrect_digests': 0, 'status': 'PASS'}:
        raise AssertionError(out)
    return out


def campaign(conn, output, rounds):
    rng = random.Random(SEED)
    fixture = json.loads((HERE / 'curated.json').read_text())
    initial = {r['event_id']: r.copy() for r in fixture['rows']}
    overlay = json.loads((HERE / 'synthetic-corrections.json').read_text())
    model = fold(initial, overlay)
    accounts = sorted({d['account'] for d in initial.values()})
    origin = datetime(2026, 5, 1, tzinfo=timezone.utc)
    history = [('2026-04-30T00:00:00Z', initial), (origin.isoformat(), model)]
    retired = {x['event_id'] for x in overlay if x['op'] == 'delete'}
    version = 1
    counts = state_counts(conn)
    assert counts[0] == version and daily(conn) == rows_of(model)
    totals = collections.Counter()
    results = collections.Counter()
    seen = set()
    fail = 0
    started = time.monotonic()
    with output.open('w') as log:
        for round_i in range(rounds):
            # Keep valid-key and exact-retry tied to a distinct request in this round.
            prior = None
            for j, family in enumerate(FAMILIES):
                case = round_i * len(FAMILIES) + j + 1
                eid = f'synthetic-qa-{case:04}'
                day = f'2025-12-{rng.randint(1,31):02}'
                minor = rng.randint(1, 5000000)
                account = rng.choice(accounts)
                existing = rng.choice(sorted(model))
                old = model[existing]
                stamp = (origin + timedelta(seconds=case)).isoformat()
                new = dict(
                    event_id=eid, op='insert', account=account, effective_on=day, amount_pence=minor
                )
                req = dict(
                    key=f'qa-campaign-{case:04}',
                    parent=version,
                    recorded=stamp,
                    events=[new],
                    treatment=TREATMENT,
                )
                expected, marker = 'commit', None
                if family == 'zero-adjustment':
                    new['amount_pence'] = 0
                elif family == 'credit-note':
                    new['amount_pence'] = -minor
                elif family == 'first-day':
                    new['effective_on'] = '2025-12-01'
                elif family == 'last-day':
                    new['effective_on'] = '2025-12-31'
                elif family in ('account-transfer', 'date-correction', 'sign-reversal'):
                    update = {
                        **new,
                        'event_id': existing,
                        'op': 'update',
                        'account': old['account'],
                        'effective_on': old['effective_on'],
                        'amount_pence': old['amount_pence'],
                    }
                    if family == 'account-transfer':
                        update['account'] = rng.choice([a for a in accounts if a != old['account']])
                    elif family == 'date-correction':
                        update['effective_on'] = rng.choice(
                            [
                                f'2025-12-{d:02}'
                                for d in range(1, 32)
                                if f'2025-12-{d:02}' != old['effective_on']
                            ]
                        )
                    else:
                        update['amount_pence'] = (
                            -old['amount_pence'] if old['amount_pence'] else -minor
                        )
                    req['events'] = [update]
                elif family == 'void-invoice':
                    req['events'] = [dict(event_id=existing, op='delete')]
                elif family == 'paired-offset':
                    req['events'].append(
                        {**new, 'event_id': eid + '-offset', 'amount_pence': -minor}
                    )
                elif family == 'multi-item-import':
                    req['events'].extend(
                        {
                            **new,
                            'event_id': eid + f'-{k}',
                            'account': rng.choice(accounts),
                            'effective_on': f'2025-12-{rng.randint(1,31):02}',
                            'amount_pence': rng.randint(-5000000, 5000000),
                        }
                        for k in range(rng.randint(2, 9))
                    )
                elif family == 'exact-retry':
                    assert prior
                    req = prior.copy()
                    expected = 'replay'
                elif family == 'valid-key-different-payload':
                    assert prior
                    req = {**prior, 'events': [new]}
                    expected, marker = 'reject', 'idempotency conflict'
                elif family == 'old-parent':
                    req['parent'] = version - 1
                    expected, marker = 'reject', 'stale parent'
                elif family == 'closed-period':
                    req['treatment'] = 'DENY_CLOSED_PERIOD'
                    expected, marker = 'reject', 'closed period'
                elif family == 'unknown-account':
                    new['account'] = f'Unmapped business unit {round_i}'
                    expected, marker = 'reject', 'account or amount out of scope'
                elif family == 'impossible-calendar-day':
                    new['effective_on'] = '2025-12-' + ('00' if round_i % 2 else '32')
                    expected, marker = 'reject', 'date/time field value out of range'
                elif family == 'fractional-minor-unit':
                    new['amount_pence'] = minor + 0.5
                    expected, marker = 'reject', 'typed correction required'
                elif family == 'text-minor-unit':
                    new['amount_pence'] = str(minor)
                    expected, marker = 'reject', 'typed correction required'
                elif family == 'amount-limit':
                    new['amount_pence'] = (10**12 + minor) * rng.choice((-1, 1))
                    expected, marker = 'reject', 'account or amount out of scope'
                elif family == 'duplicate-id':
                    req['events'].append({**new, 'amount_pence': minor + 1})
                    expected, marker = 'reject', 'duplicate or missing event identity'
                elif family == 'missing-id':
                    del new['event_id']
                    expected, marker = 'reject', 'duplicate or missing event identity'
                elif family == 'void-missing-invoice':
                    req['events'] = [dict(event_id=eid, op='delete')]
                    expected, marker = 'reject', 'invalid event lineage'
                elif family == 'unknown-field':
                    new['note'] = 'Spreadsheet import transmitted an unsupported column'
                    expected, marker = 'reject', 'typed correction required'
                elif family == 'reused-retired-identity':
                    new['event_id'] = rng.choice(sorted(retired))
                    expected, marker = 'reject', 'invalid event lineage'
                elif family == 'mixed-valid-invalid-import':
                    req['events'].append(
                        {**new, 'event_id': eid + '-invalid', 'amount_pence': 'not a number'}
                    )
                    expected, marker = 'reject', 'typed correction required'
                elif family in ('equal-recorded-time', 'backdated-record-time'):
                    req['recorded'] = (
                        history[-1][0] if family == 'equal-recorded-time' else history[-2][0]
                    )
                    expected, marker = 'reject', 'nonmonotonic recorded time'
                elif family in ('positive-infinity-record-time', 'negative-infinity-record-time'):
                    req['recorded'] = 'infinity' if family.startswith('positive') else '-infinity'
                    expected, marker = 'reject', 'invalid batch'
                fingerprint = digest(req)
                # Retry intentionally repeats the approved request; outcome/expected sequence distinguish it.
                unique = digest({'case_family': family, 'request': req})
                if unique in seen:
                    raise AssertionError(f'duplicate scenario input {family} {case}')
                seen.add(unique)
                historical_stamp, historical_model = rng.choice(history)
                effective_day = f'2025-12-{rng.randint(1,31):02}'
                original_rows = rows_of(model)
                original_counts = state_counts(conn)
                expected_rows = (
                    rows_of(fold(model, req['events'])) if expected == 'commit' else original_rows
                )
                expected_revision = version + 1 if expected in ('commit',) else version
                rec = dict(
                    case_id=f'DC-{case:04}',
                    family=family,
                    seed=SEED,
                    request=req,
                    request_sha256=fingerprint,
                    unique_scenario_sha256=unique,
                    expected={
                        'decision': expected,
                        'error_contains': marker,
                        'head': expected_revision,
                        'daily_rows_sha256': digest(expected_rows),
                        'historical': {
                            'known_at': historical_stamp,
                            'effective_through': effective_day,
                            'rows_sha256': digest(rows_of(historical_model, effective_day)),
                        },
                    },
                )
                began = time.monotonic()
                try:
                    # A rejected input uses one independent transaction; rollback a surprising success.
                    try:
                        with conn.transaction():
                            result = invoke(conn, req)
                            if expected == 'reject':
                                raise AssertionError(f'Unexpected commit: {result}')
                    except psycopg.Error as exc:
                        if expected != 'reject' or marker not in str(exc):
                            raise AssertionError(f'Unexpected database error: {exc}') from exc
                        result = {
                            'status': 'REJECT',
                            'error': str(exc).splitlines()[0],
                            'sqlstate': exc.sqlstate,
                        }
                    if expected == 'commit':
                        assert result['status'] == 'PENDING_INDEPENDENT_AUDIT'
                        assert result['version'] == version + 1
                        version += 1
                        model = fold(model, req['events'])
                        history.append((req['recorded'], model))
                        retired.update(
                            ev['event_id'] for ev in req['events'] if ev['op'] == 'delete'
                        )
                        prior = req.copy()
                        audit = head_audit(conn, version)
                    elif expected == 'replay':
                        assert result['status'] == 'IDEMPOTENT_REPLAY'
                        audit = None
                    else:
                        audit = None
                    observed_rows = daily(conn)
                    observed_hist = full(conn, historical_stamp, effective_day)
                    observed_counts = state_counts(conn)
                    assert observed_rows == expected_rows
                    assert observed_hist == rows_of(historical_model, effective_day)
                    assert observed_counts[0] == expected_revision
                    if expected != 'commit':
                        assert observed_counts == original_counts
                    else:
                        assert observed_counts[1] == original_counts[1] + 1
                        assert observed_counts[2] == original_counts[2] + len(req['events'])
                    rec['actual'] = {
                        'result': result,
                        'head': observed_counts[0],
                        'daily_rows_sha256': digest(observed_rows),
                        'historical_rows_sha256': digest(observed_hist),
                        'row_counts_before': original_counts,
                        'row_counts_after': observed_counts,
                        'audit': audit,
                    }
                    rec['status'] = 'PASS'
                except Exception as exc:
                    rec['actual'] = {'error': repr(exc)}
                    rec['status'] = 'FAIL'
                    fail += 1
                rec['elapsed_ms'] = round((time.monotonic() - began) * 1000, 3)
                log.write(canonical(rec) + '\n')
                log.flush()
                totals[family] += 1
                results[(family, rec['status'])] += 1
                if rec['status'] == 'FAIL':
                    print(
                        f"{rec['case_id']} {family}: {rec['actual']}", file=sys.stderr, flush=True
                    )
        assert state_counts(conn)[0] == version
        assert daily(conn) == rows_of(model)
        assert all(x == rounds for x in totals.values())
        assert full(conn, history[0][0], '2025-12-31') == rows_of(initial)
    print(
        json.dumps(
            {
                'scope': 'Disposable PostgreSQL; AI-executed synthetic scenario campaign, not human field testing.',
                'seed': SEED,
                'cases': len(seen),
                'pass': len(seen) - fail,
                'fail': fail,
                'families': {
                    k: {'pass': results[(k, 'PASS')], 'fail': results[(k, 'FAIL')]}
                    for k in FAMILIES
                },
                'final_head': version,
                'final_events': len(model),
                'elapsed_s': round(time.monotonic() - started, 2),
                'archive_preserved': True,
                'case_file_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
            },
            indent=2,
        )
    )
    return 1 if fail else 0


def finite_only(conn):
    req = dict(
        key='qa-infinity-red',
        parent=1,
        recorded='infinity',
        treatment=TREATMENT,
        events=[
            dict(
                event_id='synthetic-finite-test',
                op='insert',
                effective_on='2025-12-15',
                account='DG Road Transport Group',
                amount_pence=1,
            )
        ],
    )
    try:
        with conn.transaction():
            result = invoke(conn, req)
            raise AssertionError(
                f'Expected rejection of nonfinite recorded timestamp, got {result}'
            )
    except psycopg.Error as exc:
        assert 'invalid batch' in str(exc), exc
    print('PASS finite recorded timestamp guard; durable head unchanged')
    assert state_counts(conn)[0] == 1
    return 0


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=pathlib.Path)
    p.add_argument('--rounds', type=int, default=ROUNDS)
    p.add_argument('--finite-only', action='store_true')
    args = p.parse_args()
    assert os.getenv('CHRONOS_CAMPAIGN_DISPOSABLE') == 'yes', 'Run disposable wrapper only'
    assert 1 <= args.rounds <= 40
    with psycopg.connect(
        host='127.0.0.1',
        port=int(os.environ['PGPORT']),
        user='chronos_owner',
        dbname='postgres',
        autocommit=True,
        connect_timeout=5,
    ) as conn:
        conn.execute("SET statement_timeout='10s'")
        assert conn.execute('SELECT version FROM ' + SCHEMA + 'head').fetchone()[0] == 1
        conn.execute("SET TIME ZONE 'UTC'")
        print(f"Native PostgreSQL {conn.info.server_version}", file=sys.stderr)
        if args.finite_only:
            sys.exit(finite_only(conn))
        assert (
            args.output and not args.output.exists()
        ), 'Use a new evidence file; never overwrite evidence'
        sys.exit(campaign(conn, args.output, args.rounds))
