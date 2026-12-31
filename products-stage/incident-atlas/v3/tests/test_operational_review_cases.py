"""Frozen operational cases for local Atlas; never invokes external endpoints."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from diagnosis import inspect, investigate
from ordered import investigate_ordered
from retrospective import load, review

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    ).hexdigest()


def extract(result):
    return {
        'status': result['status'],
        'reason': result.get('reason'),
        'missing_signals': result.get('missing_signals', []),
        'candidate_repairs': result.get('one_minimal', []),
        'attribution': result.get('attribution'),
        'executions': result.get('executions'),
        'group_states': [g['state'] for g in result.get('trial_groups', [])],
    }


def cases():
    archived = json.loads((ROOT / 'evidence/observed.json').read_text())['local_cases']
    healthy = archived['healthy-complete']['representative_packets']['baseline']
    failing = archived['masked-chain']['representative_packets']['baseline']
    missing = deepcopy(failing)
    missing['spans'].pop()
    bad_parent = deepcopy(healthy)
    child = next(s for s in bad_parent['spans'] if s['parent_id'] is not None)
    child['parent_id'] = '0' * 16
    conflict = deepcopy(healthy)
    conflict['spans'][0]['attributes']['http.response.status_code'] = 503

    items = [
        (
            'Complete healthy trace',
            healthy,
            investigate,
            'NO_FAILURE_OBSERVED',
            [],
            'Avoid proposing an intervention when no fixture failure is observed.',
        ),
        (
            'Interrupted downstream telemetry',
            missing,
            investigate,
            'REVIEW',
            ['complete_route_and_span_manifest'],
            'One visible symptom cannot establish a recovery plan.',
        ),
        (
            'Trace context does not join',
            bad_parent,
            investigate_ordered,
            'REVIEW',
            ['valid_trace_identity_parentage_and_time'],
            'Wrongly linked spans cannot justify changing another service.',
        ),
        (
            'Collector and HTTP disagree',
            conflict,
            investigate,
            'REVIEW',
            ['consistent_http_and_terminal_status'],
            'A status conflict must be resolved before any intervention.',
        ),
        (
            'Probe packet unavailable',
            None,
            investigate,
            'REVIEW',
            ['complete_collector_packet'],
            'An absent observation is not a service outage.',
        ),
    ]
    records = []
    previous = None

    def record(name, raw_input, output, why, expected):
        nonlocal previous
        assert output['status'] == expected
        body = {
            'encoding': 'atlas-operational-case/1-json-utf8',
            'decision': output['status'],
            'evidence_sha256': digest(raw_input),
            'outcome_sha256': digest(output),
            'previous_receipt': previous,
            'policy_version': 'atlas-local-observation-contract-v1',
            'actor': 'local-replay-harness',
            'signature': None,
            'scope': 'Frozen local/public fixture; not a production or independent causal claim.',
        }
        receipt_hash = digest(body)
        records.append(
            {
                'name': name,
                'input': raw_input,
                'observed': output,
                'why_it_matters': why,
                'residual_risk': 'Complete local telemetry does not establish independent production causation.',
                'receipt': body,
                'receipt_sha256': receipt_hash,
            }
        )
        previous = receipt_hash

    for name, packet, engine, expected, signals, why in items:
        result = engine(lambda *_: packet, max_executions=3)
        observed = extract(result)
        assert observed['missing_signals'] == signals, (name, observed)
        assert observed['candidate_repairs'] == [] and observed['executions'] == 3
        if packet is not None and expected == 'REVIEW':
            check = inspect(packet)
            assert check['failed_routes'] is None and check['leaf_baseline'] == []
        if expected == 'REVIEW':
            assert observed['group_states'] == ['REVIEW']
        record(name, packet, observed, why, expected)

    incident = load()[0]
    first = incident['observations'][0]['published_at']
    final = incident['observations'][-1]['published_at']
    for name, cutoff, expected, signals in [
        ('Public notice before attribution', first, 'REVIEW', ['explicit_provider_attribution']),
        ('Final public provider report', final, 'PROVIDER_FINAL_ATTRIBUTION', []),
    ]:
        result = review(incident, cutoff)
        assert result['missing_signals'] == signals
        assert result['independent_causal_validation'] is False
        assert result['provider_claim_only'] is True
        record(
            name,
            {'incident': incident, 'cutoff': cutoff},
            extract(result),
            'A later provider statement cannot be used to decide what was known earlier.',
            expected,
        )
    altered = deepcopy(incident)
    contradiction = deepcopy(altered['observations'][-1])
    contradiction.update(
        id='synthetic-contradiction',
        asserted_class='REGIONAL_NETWORK_CAPACITY',
        summary='Synthetic conflicting attribution used only in the test.',
    )
    altered['observations'].append(contradiction)
    result = review(altered, final)
    assert result['missing_signals'] == ['reconciled_provider_attribution']
    assert result['attribution'] is None
    record(
        'Conflicting provider attribution',
        {'incident': altered, 'cutoff': final},
        extract(result),
        'A conflict requires qualified review instead of silently selecting one cause.',
        'REVIEW',
    )
    return {'cases': records, 'last_receipt_sha256': previous}


class OperationalReviewCases(unittest.TestCase):
    def test_cases_and_repeatability(self):
        self.assertEqual(cases(), cases())
        self.assertEqual(len(cases()['cases']), 8)

    def test_receipt_chain_integrity(self):
        previous = None
        for case in cases()['cases']:
            receipt = case['receipt']
            self.assertEqual(receipt['previous_receipt'], previous)
            self.assertEqual(receipt['evidence_sha256'], digest(case['input']))
            self.assertEqual(receipt['outcome_sha256'], digest(case['observed']))
            self.assertEqual(case['receipt_sha256'], digest(receipt))
            previous = case['receipt_sha256']


if __name__ == '__main__':
    print(json.dumps(cases(), sort_keys=True, indent=2))
