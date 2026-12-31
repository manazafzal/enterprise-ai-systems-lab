from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json

ROOT = Path(__file__).parent


def digest(v):
    return sha256(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def q(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (dict, list)):
        # Format executable SQL fixture data over multiple short lines.
        return "'" + json.dumps(v, indent=2, ensure_ascii=False).replace("'", "''") + "'::jsonb"
    return "'" + str(v).replace("'", "''") + "'"


out = ['BEGIN;']


def insert(table, cols, vals):
    out.append(
        'INSERT INTO portfolio_v3_atlas.'
        + table
        + ' ('
        + ','.join(cols)
        + ') VALUES (\n'
        + ',\n'.join(q(v) for v in vals)
        + '\n);'
    )


def incident(id, title, kind, url, manifest):
    insert(
        'incidents',
        [
            'tenant_id',
            'incident_id',
            'version',
            'title',
            'source_kind',
            'source_url',
            'manifest_sha256',
            'public_demo',
        ],
        ['public-study', id, 1, title, kind, url, digest(manifest), True],
    )


def observation(id, oid, at, kind, signal, claim, details):
    insert(
        'observations',
        [
            'tenant_id',
            'incident_id',
            'version',
            'observation_id',
            'published_at',
            'kind',
            'signal_group',
            'asserted_class',
            'details',
        ],
        ['public-study', id, 1, oid, at, kind, signal, claim, details],
    )


def audit(id, rid, at, status, result):
    insert(
        'audit_outcomes',
        [
            'tenant_id',
            'incident_id',
            'version',
            'run_id',
            'as_of',
            'engine_version',
            'status',
            'result',
            'result_sha256',
        ],
        ['public-study', id, 1, rid, at, 'atlas-v3-local-1', status, result, digest(result)],
    )


def hypothesis(id, rid, hi, dis, witness):
    insert(
        'evaluated_hypotheses',
        [
            'tenant_id',
            'incident_id',
            'version',
            'run_id',
            'hypothesis_id',
            'disposition',
            'witnesses',
        ],
        ['public-study', id, 1, rid, hi, dis, witness],
    )


data = json.loads((ROOT / 'data/public-incidents.json').read_text())
evidence = json.loads((ROOT / 'evidence/observed.json').read_text())
for row in data['incidents']:
    id = row['id']
    incident(id, row['title'], 'provider_public_notice', row['source_url'], row)
    for o in row['observations']:
        observation(
            id, o['id'], o['published_at'], o['kind'], o['signal_group'], o['asserted_class'], o
        )
    for r in [v for v in evidence['public_replays'] if v['incident'] == id]:
        rid = 'asof-' + r['visible_observations'][-1]['id']
        compact = {
            k: v for k, v in r.items() if k not in ('visible_observations', 'candidate_hypotheses')
        }
        compact['visible_count'] = len(r['visible_observations'])
        compact['observation_ids'] = [o['id'] for o in r['visible_observations']]
        audit(id, rid, r['as_of'], r['status'], compact)
        for h in r['candidate_hypotheses']:
            hypothesis(id, rid, h['class'], h['state'], h['witness_ids'])
titles = {
    'masked-chain': 'Twenty-service masked-failure replay',
    'missing-span': 'Missing exported span — fail closed',
    'unstable-repeat': 'Inconsistent repeated behavior — human review',
    'healthy-complete': 'Complete healthy control',
    'budget-review': 'Exhausted intervention budget — human review',
    'order-sensitive': 'Ordered stateful recovery fixture — non-monotone counterexample',
}
for id, r in evidence['local_cases'].items():
    incident(id, titles[id], 'owned_local_otel_fixture', None, r)
    packets = r['representative_packets']
    at = []
    for packet_label, p in packets.items():
        for s in p['spans']:
            # Actual OTel nanosecond timestamp retained verbatim in normalized details.
            t = datetime.fromtimestamp(s['end_ns'] / 1e9, tz=timezone.utc).isoformat()
            at.append(t)
            observation(
                id, packet_label + '-' + s['span_id'], t, 'OTEL_SPAN', packet_label, None, s
            )
    rid = 'local-observed'
    compact = {k: v for k, v in r.items() if k != 'representative_packets'}
    compact['representative_packet_manifest'] = {
        k: {
            'emitted_count': v['emitted_count'],
            'visible_count': len(v['spans']),
            'outcomes': v['outcomes'],
            'trial': v['trial'],
            'reset_sha256': v['reset_sha256'],
            'final_state_sha256': v['final_state_sha256'],
            'transitions': v['transitions'],
        }
        for k, v in packets.items()
    }
    audit(id, rid, max(at), r['status'], compact)
    for leaf in sorted(
        {s for t in (r.get('baseline') or {}).get('trials', []) for s in t['leaf_baseline']}
    ):
        hypothesis(id, rid, leaf, 'OBSERVED_LEAF', ['baseline repeated traces'])
    for member in r['one_minimal']:
        hypothesis(
            id,
            rid,
            member,
            'REPEATED_INTERVENTION_MEMBER',
            ['fresh full replay and each member removal'],
        )
out.append('COMMIT;')
(ROOT / 'backend/seed.sql').write_text('\n'.join(out) + '\n')
print('seed bytes', (ROOT / 'backend/seed.sql').stat().st_size)
