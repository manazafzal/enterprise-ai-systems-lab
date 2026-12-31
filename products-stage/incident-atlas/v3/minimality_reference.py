"""Exhaustive, bounded local alternative and ordered evidence; no external effects."""

from itertools import combinations, permutations
import json
from cluster import Cluster
from diagnosis import inspect, investigate
from ordered import REGISTRY, investigate_ordered


def reference(run, registry, ordered=False, budget=None, repeats=3):
    """Enumerate the exact finite domain independently of candidate search."""
    registry = tuple(registry)
    if len(registry) > 4 or len(set(registry)) != len(registry) or repeats != 3:
        raise ValueError('bounded fixture registry only')
    enum = permutations if ordered else combinations
    candidates = [x for k in range(len(registry) + 1) for x in enum(registry, k)]
    bound = len(candidates) * repeats
    budget = bound if budget is None else budget
    if isinstance(budget, bool) or not isinstance(budget, int) or not 0 <= budget <= 195:
        raise ValueError('invalid budget')
    results = []
    count = 0
    reset = None
    for candidate in candidates:
        if count + repeats > budget:
            break
        trials = []
        for k in range(repeats):
            packet = run(candidate, k)
            count += 1
            checked = inspect(packet)
            if reset is None:
                reset = checked['reset_sha256']
            decision = checked['complete'] and checked['reset_sha256'] == reset
            trials.append(
                {
                    'complete': decision,
                    'statuses': [r['status'] for r in packet['outcomes']],
                    'reset_sha256': checked['reset_sha256'],
                    'trace_sha256': checked['trace_sha256'],
                    'elapsed_ms': checked['elapsed_ms'],
                }
            )
        successes = sum(t['complete'] and all(s == 200 for s in t['statuses']) for t in trials)
        state = (
            'REVIEW'
            if not all(t['complete'] for t in trials) or successes not in (0, repeats)
            else 'SUCCESS' if successes == repeats else 'FAILURE'
        )
        results.append({'candidate': list(candidate), 'state': state, 'trials': trials})
    winners = [r['candidate'] for r in results if r['state'] == 'SUCCESS']
    complete = len(results) == len(candidates) and all(r['state'] != 'REVIEW' for r in results)
    minimum = min(map(len, winners)) if complete and winners else None
    # In a non-monotone domain two removals can restore success when either
    # removal alone fails. Only single deletions are relevant to 1-minimality.
    winning_sets = {frozenset(x) for x in winners}
    one_minimal = (
        [x for x in winners if all(frozenset(x) - {item} not in winning_sets for item in x)]
        if complete and not ordered
        else None
    )
    return {
        'status': 'EXHAUSTIVE_FIXTURE_PROOF' if complete else 'REVIEW',
        'ordered': ordered,
        'registry': list(registry),
        'domain_size': len(candidates),
        'tested': len(results),
        'executions': count,
        'budget': budget,
        'remaining_candidates': len(candidates) - len(results),
        'minimum_count': minimum,
        'minimum_witnesses': [x for x in winners if len(x) == minimum],
        'one_minimal_witnesses': one_minimal,
        'trials': results,
        'scope': 'Owned resettable fixture only; ordered domain excludes repeated actions.',
    }


def evaluate(cluster):
    registry = ('s02', 's04', 's14')
    run = cluster.alternative_runner()
    oracle = reference(run, registry)
    assert oracle['minimum_count'] == 1 and ['s02'] in oracle['minimum_witnesses']
    assert ['s04', 's14'] in oracle['one_minimal_witnesses']
    runs = []
    for order in [registry, tuple(reversed(registry))]:
        out = investigate(run, order)
        assert out['status'] == 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE'
        runs.append(
            {
                'input_order': list(order),
                'canonical_order': sorted(order),
                'result': out['one_minimal'],
                'executions': out['executions'],
                'trial_groups': out['trial_groups'],
                'count_regret': len(out['one_minimal']) - oracle['minimum_count'],
            }
        )
    truncated = reference(run, registry, budget=6)
    assert truncated['status'] == 'REVIEW' and truncated['minimum_count'] is None
    stateful = cluster.stateful_runner()
    ordered = reference(stateful, REGISTRY, ordered=True)
    assert ordered['minimum_count'] == 3 and ordered['executions'] == 195
    bounded = investigate_ordered(stateful)
    assert bounded['ordered_sequence'] in ordered['minimum_witnesses']
    return {
        'alternative': oracle,
        'two_input_orders': runs,
        'truncated': truncated,
        'ordered_oracle': ordered,
        'bounded_ordered': {k: v for k, v in bounded.items() if k != 'representative_packets'},
    }


if __name__ == '__main__':
    with Cluster() as c:
        result = evaluate(c)
    print(json.dumps(result, indent=2))
