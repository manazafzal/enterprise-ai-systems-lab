"""Native PostgreSQL property test and independently signed checkpoint (local synthetic data only)."""

import base64, collections, hashlib, json, os, pathlib, random, subprocess, tempfile, time
import test_postgres as test

HERE = pathlib.Path(__file__).resolve().parent


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()


def checkpoint_state(format_version=2):
    # V1 historical hash serialized ISO timestamps in Australia/Brisbane (+10).
    # V2 new test anchors use UTC. Set timezone on each query session explicitly.
    timezone = {1: 'Australia/Brisbane', 2: 'UTC'}[format_version]
    result = json.loads(
        test.run(
            f"""SET TIME ZONE '{timezone}'; SELECT jsonb_build_object('head',h.version,'source_hash',(SELECT data->>'source_sha256' FROM portfolio_v3_chronos.manifest WHERE singleton),'accounts',(SELECT jsonb_agg(x ORDER BY x->>'account') FROM (SELECT DISTINCT ON(account) jsonb_build_object('account',account,'version',version,'digest',digest) x,account FROM portfolio_v3_chronos.account_digest WHERE version<=h.version ORDER BY account,version DESC) q),'batches',(SELECT jsonb_agg(jsonb_build_object('version',version,'request_hash',request_hash,'kind',kind,'recorded_at',recorded_at) ORDER BY version) FROM portfolio_v3_chronos.batch WHERE version<=h.version)) FROM portfolio_v3_chronos.head h WHERE singleton;"""
        )
    )
    return {
        'format': f'DATA_CHRONOS_EXTERNAL_CHECKPOINT_V{format_version}',
        'head': result['head'],
        'source_hash': result['source_hash'],
        'rolling_account_root': digest(result['accounts']),
        'batch_chain_root': digest(result['batches']),
        'accounts': result['accounts'],
        'batch_count': len(result['batches']),
        'scope': 'Local fixture checkpoint; public key must be pinned independently, not trusted from the database.',
    }


def command(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def signature_checkpoint(work):
    private = work / 'private.pem'
    public = work / 'public.pem'
    msg = work / 'checkpoint.json'
    sig = work / 'checkpoint.sig'
    command('openssl', 'genpkey', '-algorithm', 'ED25519', '-out', str(private))
    command('openssl', 'pkey', '-in', str(private), '-pubout', '-out', str(public))
    msg.write_bytes(canonical(checkpoint_state()))
    command(
        'openssl',
        'pkeyutl',
        '-sign',
        '-rawin',
        '-inkey',
        str(private),
        '-in',
        str(msg),
        '-out',
        str(sig),
    )
    private.unlink()
    return msg, public, sig


def verify_signature(msg, pub, sig):
    return (
        subprocess.run(
            [
                'openssl',
                'pkeyutl',
                '-verify',
                '-rawin',
                '-pubin',
                '-inkey',
                str(pub),
                '-in',
                str(msg),
                '-sigfile',
                str(sig),
            ],
            capture_output=True,
        ).returncode
        == 0
    )


def model_daily(state):
    accum = collections.defaultdict(lambda: [0, 0])
    for e in state.values():
        k = (e['account'], e['effective_on'])
        accum[k][0] += 1
        accum[k][1] += e['amount_pence']
    return {k: tuple(v) for k, v in accum.items()}


def row_map(table):
    raw = test.run(
        'SELECT coalesce(jsonb_agg(to_jsonb(q)),\'[]\') FROM (SELECT account,effective_on,event_count,amount_pence FROM '
        + table
        + ' ORDER BY account,effective_on) q;'
    )
    return {
        (x['account'], x['effective_on']): (int(x['event_count']), int(x['amount_pence']))
        for x in json.loads(raw)
    }


def verify_archived_checkpoint():
    # Verify the historical anchor against the actual DB before issuing a new test anchor.
    # Pin the existing public key separately from any data returned by the DB.
    historical_public = HERE / 'checkpoint-public.pem'
    historical_msg = HERE / 'checkpoint.json'
    historical_key_hash = '6a8474cba36ea9fe6ee1593f65942bfbf74b12756ed911a3cc3ac1a16f02785b'
    assert hashlib.sha256(historical_public.read_bytes()).hexdigest() == historical_key_hash
    historical = json.loads(historical_msg.read_bytes())
    with tempfile.TemporaryDirectory(prefix='chronos-archive-verify-') as tmp:
        sig = pathlib.Path(tmp) / 'archive.sig'
        sig.write_bytes(
            base64.b64decode((HERE / 'checkpoint-signature.b64').read_text().strip(), validate=True)
        )
        assert verify_signature(historical_msg, historical_public, sig)
        assert historical == checkpoint_state(
            1
        ), 'historical checkpoint differs from reconstructed V1 state'
        utc = checkpoint_state(2)
        assert utc['rolling_account_root'] == historical['rolling_account_root']
        assert utc['batch_chain_root'] != historical['batch_chain_root']
    return historical, utc


def main():
    fixture = json.loads((HERE / 'curated.json').read_text())
    overlay = json.loads((HERE / 'synthetic-corrections.json').read_text())
    state = {r['event_id']: r.copy() for r in fixture['rows']}
    for e in overlay:
        if e['op'] == 'delete':
            state.pop(e['event_id'])
        else:
            state[e['event_id']] = e.copy()
    account_list = sorted({r['account'] for r in fixture['rows']})
    base_before = canonical(test.query('baseline'))
    corrected_before = canonical(test.query('corrected'))
    assert test.head() == 1 and model_daily(state) == row_map('portfolio_v3_chronos.daily_balance')
    historical, utc = verify_archived_checkpoint()
    # Issue a new test-only V2 proof, limited to a temporary directory and erased on exit.
    with tempfile.TemporaryDirectory(prefix='chronos-anchor-') as tmp:
        msg, pub, sig = signature_checkpoint(pathlib.Path(tmp))
        assert verify_signature(msg, pub, sig)
        anchor = json.loads(msg.read_bytes())
        assert anchor == checkpoint_state()
        # Test one byte change in a copy fails signature verification.
        changed = pathlib.Path(tmp) / 'changed.json'
        changed.write_bytes(msg.read_bytes() + b' ')
        assert not verify_signature(changed, pub, sig)
        original = test.DB
        try:
            test.DB = os.environ['PGOLDERDB']
            assert (
                json.loads(test.run('SELECT portfolio_v3_chronos.audit_head();'))['status']
                == 'PASS'
            )
            old = checkpoint_state()
            assert (
                old['head'] == 0
                and anchor['head'] == 1
                and anchor != old
                and anchor['batch_chain_root'] != old['batch_chain_root']
            )
        finally:
            test.DB = original
        pubhash = hashlib.sha256(pub.read_bytes()).hexdigest()
    # Train no models; randomized model-based property test of actual SQL changes.
    rng = random.Random(71915)
    model_times = []
    operations = 0
    for step in range(10):
        # Fifty distinct existing IDs plus fifty newly invented synthetic IDs each batch.
        changed = rng.sample(sorted(state), 50)
        batch = []
        for eid in changed[:25]:
            batch.append(
                {
                    'event_id': eid,
                    'op': 'update',
                    'account': rng.choice(account_list),
                    'effective_on': f'2025-12-{rng.randint(1,31):02}',
                    'amount_pence': rng.randint(-50000, 50000),
                }
            )
        for eid in changed[25:]:
            batch.append({'event_id': eid, 'op': 'delete'})
        for j in range(50):
            batch.append(
                {
                    'event_id': f'synthetic-prop-{step}-{j}',
                    'op': 'insert',
                    'account': rng.choice(account_list),
                    'effective_on': f'2025-12-{rng.randint(1,31):02}',
                    'amount_pence': rng.randint(-50000, 50000),
                }
            )
        rng.shuffle(batch)
        parent = 1 + step
        known = f'2026-05-{2+step:02}T00:00:00Z'
        t = time.perf_counter()
        assert (
            json.loads(test.run(test.apply(f'model-batch-{step:03}', parent, known, batch)))[
                'version'
            ]
            == parent + 1
        )
        for e in batch:
            if e['op'] == 'delete':
                state.pop(e['event_id'])
            else:
                state[e['event_id']] = e.copy()
        operations += len(batch)
        expected = model_daily(state)
        assert expected == row_map('portfolio_v3_chronos.daily_balance')
        assert expected == row_map(f"portfolio_v3_chronos.full_rebuild('{known}','2025-12-31')")
        audit = json.loads(test.run('SELECT portfolio_v3_chronos.audit_head();'))
        assert (
            audit['status'] == 'PASS'
            and audit['mismatched_keys'] == 0
            and audit['incorrect_digests'] == 0
        )
        model_times.append(round((time.perf_counter() - t) * 1000, 3))
    assert operations == 1000 and test.head() == 11
    # Explicit boundary family lives after the ten historical batches to preserve their denominator.
    # Deterministically choose extant IDs and independently retain before-state.
    sample = sorted(state)[:5]
    a, b, c, d, e = [state[k] for k in sample]
    next_account = next(x for x in account_list if x != c['account'])
    next_day = '2025-12-01' if b['effective_on'] != '2025-12-01' else '2025-12-31'
    boundary = [
        dict(
            event_id=sample[0],
            op='update',
            account=a['account'],
            effective_on=a['effective_on'],
            amount_pence=a['amount_pence'],
        ),
        dict(
            event_id=sample[1],
            op='update',
            account=b['account'],
            effective_on=next_day,
            amount_pence=b['amount_pence'],
        ),
        dict(
            event_id=sample[2],
            op='update',
            account=next_account,
            effective_on=c['effective_on'],
            amount_pence=c['amount_pence'],
        ),
        dict(
            event_id=sample[3],
            op='update',
            account=d['account'],
            effective_on=d['effective_on'],
            amount_pence=-d['amount_pence'],
        ),
        dict(event_id=sample[4], op='delete'),
        dict(
            event_id='synthetic-late-boundary',
            op='insert',
            account=account_list[0],
            effective_on='2025-12-01',
            amount_pence=101,
        ),
    ]
    cutoff = '2026-05-12T00:00:00Z'
    before_boundary = model_daily(state)
    test.run(
        test.apply('model-boundary', 11, cutoff, boundary, treatment='DENY_CLOSED_PERIOD'),
        fail='closed period',
    )
    assert test.head() == 11
    assert json.loads(test.run(test.apply('model-boundary', 11, cutoff, boundary)))['version'] == 12
    for item in boundary:
        if item['op'] == 'delete':
            state.pop(item['event_id'])
        else:
            state[item['event_id']] = item
    assert before_boundary == row_map(
        "portfolio_v3_chronos.full_rebuild('2026-05-11T00:00:00Z','2025-12-31')"
    )
    assert model_daily(state) == row_map('portfolio_v3_chronos.daily_balance')
    assert model_daily(state) == row_map(
        f"portfolio_v3_chronos.full_rebuild('{cutoff}','2025-12-31')"
    )
    assert json.loads(test.run('SELECT portfolio_v3_chronos.audit_head();'))['status'] == 'PASS'
    assert (
        canonical(test.query('baseline')) == base_before
        and canonical(test.query('corrected')) == corrected_before
    )
    assert (
        test.run(
            'SELECT count(*) FROM portfolio_v3_chronos.batch WHERE version>(SELECT version FROM portfolio_v3_chronos.head WHERE singleton);'
        )
        == '0'
    )
    assert (
        test.run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision r WHERE r.version>1 AND r.event_id NOT LIKE 'synthetic-prop-%' AND r.event_id<>'synthetic-late-boundary' AND r.supersedes_version IS NULL;"
        )
        == '0'
    )
    report = {
        'scope': 'Native local PostgreSQL property test over official public baseline plus synthetic restatements; no customer data and no hosted certification. Source archived immutable. Independent external Ed25519 checkpoint with ephemeral erased key; public key requires separate pin. Restored older DB simulation has passing internal audit but fails external signed checkpoint.',
        'seed': 71915,
        'operations': operations,
        'batches': 10,
        'checks_per_batch': [
            'independent Python fold vs incremental materialization',
            'independent Python fold vs full SQL window reconstruction',
            'native audit zero discrepancies',
        ],
        'end_batch_version': 11,
        'boundary_batch_version': test.head(),
        'boundary_cases': [
            'same amount',
            'date only',
            'account move',
            'reversal',
            'deletion',
            'late insert',
            'closed period refusal',
        ],
        'batch_end_to_end_ms': model_times,
        'historical_views_byte_identical': True,
        'orphan_batches': 0,
        'archived_checkpoint': {
            'status': 'PASS',
            'archive_format': 'V1 +10 serialization',
            'archive_batch_root': historical['batch_chain_root'],
            'utc_batch_root': utc['batch_chain_root'],
        },
        'external_checkpoint': {
            'head': anchor['head'],
            'restored_older_head': old['head'],
            'signature_verified': True,
            'tampered_signature_rejected': True,
            'older_internal_audit': 'PASS',
            'older_anchor_match': False,
            'public_key_sha256': pubhash,
            'rolling_account_root': anchor['rolling_account_root'],
            'batch_chain_root': anchor['batch_chain_root'],
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    import sys

    if sys.argv[1:] == ['--verify-only']:
        old, new = verify_archived_checkpoint()
        print(
            json.dumps(
                {
                    'verified': 'PASS',
                    'archive_batch_root': old['batch_chain_root'],
                    'utc_batch_root': new['batch_chain_root'],
                    'issued_new_keys': False,
                }
            )
        )
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit('unsupported arguments')
