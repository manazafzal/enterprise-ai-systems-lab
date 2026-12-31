"""Native disposable PostgreSQL operational gates; deterministic public/synthetic fixtures."""

import json
from hashlib import sha256

from test_postgres import head, lit, query, rec, run

SCHEMA = 'portfolio_v3_chronos'
AS_OF = '2026-04-30T00:00:00Z'
LATE = '2027-01-01T12:00:00Z'


def q(sql):
    return json.loads(run(sql))


def stage(key, events, stamp=LATE):
    return q(
        f"SELECT {SCHEMA}.quarantine_late({lit(key)},{head()},{lit(stamp)},"
        f"{lit(json.dumps(events))}::jsonb)"
    )


def release_sql(key, digest, treatment='SYNTHETIC_RESTATEMENT'):
    return f"SELECT {SCHEMA}.release_late({lit(key)},{lit(digest)},{lit(treatment)})"


def close(key, digest):
    return q(f"SELECT {SCHEMA}.close_late({lit(key)},{lit(digest)},'SUPERSEDED')")


def verify():
    return q(f'SELECT {SCHEMA}.verify_revision_receipts()')


def amount_at(known):
    return int(
        run(f"SELECT sum(amount_pence) FROM {SCHEMA}.full_rebuild({lit(known)},'2025-12-31')")
    )


def historical():
    return q(f"SELECT jsonb_agg(to_jsonb(o)) FROM {SCHEMA}.full_rebuild('{AS_OF}','2025-12-31') o")


def run_all():
    cases = []
    baseline = query('baseline')
    historical_before = historical()
    current_version = head()
    corrected_amount = int(query('corrected')['summary']['amount_pence'])
    assert verify() == {'status': 'PASS', 'invalid': 0, 'receipts': 547}

    event = rec('synthetic-q-late', 23_456, date='2025-12-07')
    stage_result = stage('late-first-01', [event])
    assert stage_result['status'] == 'HOLD' and head() == current_version
    assert stage('late-first-01', [event]) == stage_result
    digest = stage_result['request_hash']
    cases.append(
        (
            'Invoice arrives after close',
            {'event': event},
            stage_result,
            'The frozen public balance does not change while late evidence awaits treatment.',
        )
    )
    run(release_sql('late-first-01', digest, 'DENY'), fail='explicit synthetic')
    run(release_sql('late-first-01', '0' * 64), fail='evidence digest mismatch')
    assert head() == current_version
    cases.append(
        (
            'Review digest or accounting treatment mismatches',
            {'key': 'late-first-01'},
            stage_result,
            'An unapproved or substituted late adjustment cannot affect the ledger.',
        )
    )

    # Prepare a later-recorded request against the same version, then advance the head.
    stale = stage('late-stale-01', [rec('synthetic-q-stale')], '2027-01-03T12:00:00Z')
    result = q(release_sql('late-first-01', digest))
    assert result['version'] == current_version + 1
    assert amount_at(LATE) == corrected_amount + event['amount_pence']
    assert historical() == historical_before and query('baseline') == baseline
    assert q(release_sql('late-first-01', digest))['status'] == 'IDEMPOTENT_REPLAY'
    assert head() == current_version + 1
    cases.append(
        (
            'Approved synthetic overlay with retry',
            {'event': event},
            result,
            'One commit only; old report remains exactly reproducible.',
        )
    )
    run(release_sql('late-stale-01', stale['request_hash']), fail='re-review required')
    assert close('late-stale-01', stale['request_hash'])['status'] == 'CLOSED'
    run(release_sql('late-stale-01', stale['request_hash']), fail='quarantine closed')
    cases.append(
        (
            'Correction reviewed against outdated account head',
            {'key': 'late-stale-01'},
            {'status': 'SUPERSEDED', 'request_hash': stale['request_hash']},
            'Different knowledge arrived first; approval must be reviewed again.',
        )
    )
    # Out-of-order effective dates on sequential knowledge, plus changed amount and later void.
    for i, (op, amount, date) in enumerate(
        [
            ('update', 31_000, '2025-12-03'),
            ('delete', None, None),
        ],
        2,
    ):
        event = (
            rec('synthetic-q-late', amount, date=date, op=op)
            if op != 'delete'
            else {'event_id': 'synthetic-q-late', 'op': 'delete'}
        )
        key = f'late-event-0{i}'
        stage_result = stage(key, [event], f'2027-01-0{i}T12:00:00Z')
        result = q(release_sql(key, stage_result['request_hash']))
        assert result['version'] == current_version + i
        # An independent integer total tracks as-of knowledge through update and void.
        assert amount_at(f'2027-01-0{i}T12:00:00Z') == corrected_amount + (amount or 0)
        assert amount_at(LATE) == corrected_amount + 23_456
        receipts = q(
            f"SELECT jsonb_agg(jsonb_build_object('reason',reason_code,'previous',previous_hash,"
            f"'hash',event_hash) ORDER BY version) FROM {SCHEMA}.revision_receipt "
            "WHERE event_id='synthetic-q-late'"
        )
        for old, new in zip(receipts, receipts[1:]):
            assert new['previous'] == old['hash']
        assert verify()['status'] == 'PASS'
        assert historical() == historical_before
        cases.append(
            (
                f'Late {op} preserves earlier knowledge',
                {'event': event},
                {'status': result['status'], 'receipt': receipts[-1]},
                'A correction or void remains linked to its superseded state.',
            )
        )

    bad = stage(
        'late-invalid-01',
        [rec('synthetic-malformed', account='unrecognized')],
        '2027-01-04T12:00:00Z',
    )
    run(release_sql('late-invalid-01', bad['request_hash']), fail='account or amount out of scope')
    assert head() == current_version + 3
    assert close('late-invalid-01', bad['request_hash'])['status'] == 'CLOSED'
    cases.append(
        (
            'Dirty account code rejected at release',
            {'account': 'unrecognized'},
            bad,
            'Failed release leaves no partial row or consumed ledger version.',
        )
    )
    run(f'UPDATE {SCHEMA}.revision_receipt SET event_hash=repeat(\'0\',64)', fail='immutable')
    run(
        f"SET ROLE service_role; SELECT {SCHEMA}.verify_revision_receipts()",
        fail='permission denied',
    )
    assert verify() == {'status': 'PASS', 'invalid': 0, 'receipts': 550}
    # Independently hash each exact database-produced UTF-8 canonical payload.
    canonical_rows = q(
        f"SELECT jsonb_agg(jsonb_build_object('canonical',payload::text,'hash',event_hash)) "
        f"FROM {SCHEMA}.revision_receipt"
    )
    assert len(canonical_rows) == 550
    assert all(
        sha256(row['canonical'].encode('utf-8')).hexdigest() == row['hash']
        for row in canonical_rows
    )
    assert q(f'SELECT {SCHEMA}.audit_head()')['status'] == 'PASS'
    assert query('baseline') == baseline
    # Test capacity guard after prior cases; close a hold and admit again.
    first_capacity = None
    for i in range(100):
        capacity_result = stage(
            f'late-capacity-{i:03}', [rec(f'synthetic-capacity-{i}')], '2027-01-05T12:00:00Z'
        )
        if i == 0:
            first_capacity = capacity_result['request_hash']
    run(
        f"SELECT {SCHEMA}.quarantine_late('late-capacity-extra',{head()},'2027-01-05T12:00:00Z','[{{}}]')",
        fail='quarantine capacity exhausted',
    )
    close('late-capacity-000', first_capacity)
    assert (
        stage('late-capacity-extra', [rec('synthetic-capacity-extra')], '2027-01-05T12:00:00Z')[
            'status'
        ]
        == 'HOLD'
    )
    cases.append(
        (
            'Pending review queue fills',
            {'pending': 100},
            {'status': 'HOLD', 'reason': 'quarantine capacity exhausted'},
            'A stalled reviewer cannot create an unlimited backlog.',
        )
    )
    return {
        'scope': 'Actual disposable PostgreSQL, pinned public spending projection and synthetic amendments.',
        'cases': [
            {
                'name': name,
                'input': inp,
                'observed': out,
                'why_it_matters': why,
                'residual_risk': 'Owner-only review workflow; no real accounting approval or production attestation.',
            }
            for name, inp, out, why in cases
        ],
        'revision_receipt_verification': verify(),
        'independent_utf8_digest_checks': len(canonical_rows),
    }


if __name__ == '__main__':
    result = run_all()
    print(json.dumps(result, sort_keys=True, indent=2))
