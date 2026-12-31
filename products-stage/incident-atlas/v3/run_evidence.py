"""Generate reproducible evidence from actual local process runs; timings/trace IDs vary."""

from cluster import Cluster, SERVICES
from diagnosis import investigate
from retrospective import evaluate_all
from ordered import investigate_ordered
from pathlib import Path
import json, platform

ROOT = Path(__file__).parent
CASES = {
    'masked-chain': {'faults': ['s02', 's04', 's14']},
    'missing-span': {'faults': ['s04'], 'mask': ['s06']},
    'unstable-repeat': {'flaky': 's02'},
    'healthy-complete': {},
    'budget-review': {'faults': ['s04']},
}


def main():
    with Cluster() as c:
        records = {}
        for name, kwargs in CASES.items():
            result = investigate(
                c.runner(**kwargs), max_executions=3 if name == 'budget-review' else 180
            )
            records[name] = result
            print(name, result['status'], result['one_minimal'], result['executions'])
        records['order-sensitive'] = investigate_ordered(c.stateful_runner())
        ordered = records['order-sensitive']
        print(
            'order-sensitive', ordered['status'], ordered['ordered_sequence'], ordered['executions']
        )
        assert ordered['reverse_state'] == ordered['strict_superset_state'] == 'FAILURE'
    expected = {
        'masked-chain': 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE',
        'missing-span': 'REVIEW',
        'unstable-repeat': 'REVIEW',
        'healthy-complete': 'NO_FAILURE_OBSERVED',
        'budget-review': 'REVIEW',
        'order-sensitive': 'REPEATED_ORDERED_SEQUENCE',
    }
    assert all(records[k]['status'] == v for k, v in expected.items())
    assert records['masked-chain']['one_minimal'] == ['s02', 's04', 's14']
    historical = evaluate_all()
    early = [z for z in historical if z['status'] == 'REVIEW']
    output = {
        'engine_version': 'atlas-v3-local-1',
        'scope': '20 actual separate localhost Python HTTP processes with OTel SDK. Synthetic faults only; public notices separate. No container or external action.',
        'environment': {
            'python': platform.python_version(),
            'services': 20,
            'routes': 4,
            'otel_sdk': '1.39.1',
            'sampler': 'always_on',
        },
        'local_cases': records,
        'public_replays': historical,
        'public_review_summary': {
            'historical_cutoffs': len(historical),
            'no_attribution_cutoffs': len(early),
            'naive_scope_guesses_before_explicit_attribution': sum(
                z['naive_scope_baseline'] is not None for z in early
            ),
            'provider_attribution_cutoffs': sum(z['attribution'] is not None for z in historical),
            'note': 'Retrospective authored mapping of two provider notices; not independent or blinded causal accuracy.',
        },
    }
    path = ROOT / 'evidence' / 'observed.json'
    path.write_text(json.dumps(output, indent=2) + '\n')
    print('wrote', path, path.stat().st_size)


if __name__ == '__main__':
    main()
