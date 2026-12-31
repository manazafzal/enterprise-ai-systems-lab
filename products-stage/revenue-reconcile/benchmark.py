import json, time
from pathlib import Path
from reconcile import analyze
from cases import *


def run():
    results = {}
    for mode in ('erp', 'fuzzy', 'exact'):
        cases = []
        start = time.perf_counter()
        for name in POS + NEG:
            r = analyze(scenario(name), mode)
            ok = r.get('allocation') == EXPECTED[name] if name in POS else r['status'] == 'HOLD'
            cases.append(
                {
                    'name': name,
                    'expected': 'PROPOSE_REVIEW' if name in POS else 'HOLD',
                    'status': r['status'],
                    'reason': r['reason'],
                    'correct': ok,
                    'allocation': r.get('allocation'),
                    'nodes': r.get('nodes'),
                }
            )
        results[mode] = {
            'cases': cases,
            'correct': sum(x['correct'] for x in cases),
            'correct_positive': sum(x['correct'] for x in cases[: len(POS)]),
            'false_proposals': sum(x['status'] == 'PROPOSE_REVIEW' for x in cases[len(POS) :]),
            'elapsed_ms': round((time.perf_counter() - start) * 1000, 3),
        }
    return {
        'scope': '20 authored heldout CSV fixtures distinct from JSON development; not independent validation, user/customer data, real ERP behavior or financial results',
        'positive': len(POS),
        'negative': len(NEG),
        'results': results,
    }


if __name__ == '__main__':
    r = run()
    Path('evidence/benchmark.json').write_text(json.dumps(r, indent=2))
    print(
        json.dumps(
            {
                k: {
                    x: v[x]
                    for x in ('correct', 'correct_positive', 'false_proposals', 'elapsed_ms')
                }
                for k, v in r['results'].items()
            },
            indent=2,
        )
    )
