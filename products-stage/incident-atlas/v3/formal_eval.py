"""Finite local causal-intervention evaluation. Ground truth from owned fixture only."""

from cluster import Cluster, SERVICES
from diagnosis import investigate, inspect
from ordered import investigate_ordered, REGISTRY
from itertools import permutations
from pathlib import Path
from copy import deepcopy
import random, json


def footprint(actions):
    return {
        'services': len(set(actions)),
        'affected_route_groups': len({int(s[1:]) // 5 for s in actions}),
    }


def score(actions, feasible, oracle_count):
    return {
        'actions': list(actions),
        'intervention_count': len(actions),
        'feasible': feasible,
        'count_regret': len(actions) - oracle_count if feasible else None,
        'blast_radius_proxy': footprint(actions),
    }


def evaluate(cluster):
    seeded = []
    # Fixed seeds, known fixture fault registry. No inference access to the injection set.
    for seed in (20261230, 20261231, 20270101):
        faults = sorted(random.Random(seed).sample(list(SERVICES), 3))
        result = investigate(cluster.runner(faults))
        assert result['status'] == 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE'
        assert result['one_minimal'] == faults
        leaf = result['leaf_substitution_comparison']
        seeded.append(
            {
                'seed': seed,
                'fixture_oracle_actions': faults,
                'oracle_definition': 'Each faulty owned adapter must be substituted by construction; not exhaustive production oracle.',
                'oracle': score(faults, True, len(faults)),
                'bounded_search': score(result['one_minimal'], True, len(faults)),
                'leaf_baseline': score(
                    leaf['substitutions'], leaf['state'] == 'SUCCESS', len(faults)
                ),
                'bounded_search_total_executions': result['executions'],
                'leaf_repeated_probe_executions': leaf['executions'],
                'baseline_reset_hashes': sorted(
                    {t['reset_sha256'] for g in result['trial_groups'] for t in g['trials']}
                ),
            }
        )
    # Degraded visibility regimes alter copies of real locally collected fixture spans only.
    base = cluster.runner(['s02', 's04', 's14'])
    oracle = ['s02', 's04', 's14']

    def naive_leaf(spans):
        errors = [s for s in spans if s['status'] == 'ERROR']
        parents = {(s['trace_id'], s['parent_id']) for s in errors}
        return sorted(
            {s['service'] for s in errors if (s['trace_id'], s['span_id']) not in parents}
        )

    decoy = cluster.runner()((), 0)['spans'][0]

    def wrap(kind):
        def degraded(actions, repeat):
            packet = deepcopy(base(actions, repeat))
            before = len(packet['spans'])
            if kind.startswith('drop'):
                fraction = float(kind[4:]) / 100
                n = round(before * fraction)
                # deterministic removal independent of fault labels
                indices = set(random.Random(20261230 + repeat).sample(range(before), n))
                packet['spans'] = [v for i, v in enumerate(packet['spans']) if i not in indices]
            elif kind == 'clock-skew':
                child = next(s for s in packet['spans'] if s['parent_id'])
                child['start_ns'] += 10_000_000_000
                child['end_ns'] += 10_000_000_000
            elif kind == 'decoy-traffic':
                packet['spans'].append(deepcopy(decoy))
                packet['emitted_count'] += 1
            return packet

        return degraded

    degraded = []
    for regime in ('drop20', 'drop50', 'clock-skew', 'decoy-traffic'):
        run = wrap(regime)
        probe = run((), 0)
        result = investigate(run)
        assert result['status'] == 'REVIEW'
        leaves = naive_leaf(probe['spans'])
        degraded.append(
            {
                'regime': regime,
                'observed_spans': len(probe['spans']),
                'manifest_emitted_count': probe['emitted_count'],
                'issues': inspect(probe)['issues'],
                'naive_leaf_baseline': leaves,
                'baseline_exact_oracle_match': leaves == oracle,
                'bounded_status': result['status'],
                'reason': result['reason'],
                'execution_count': result['executions'],
                'oracle_actions_for_evaluation_only': oracle,
            }
        )
    # Independent actual raw HTTP exhaustive oracle over the four action order registry.
    # Count all 65 distinct sequences (0..4) * 3 repeats, separate fixed oracle budget 195.
    ordered_run = cluster.stateful_runner()
    winners = []
    oracle_attempts = 0
    for k in range(len(REGISTRY) + 1):
        for sequence in permutations(REGISTRY, k):
            packets = [ordered_run(sequence, j) for j in range(3)]
            oracle_attempts += 3
            assert len({p['reset_sha256'] for p in packets}) == 1 and all(
                inspect(p)['complete'] for p in packets
            )
            if all(all(x['status'] == 200 for x in p['outcomes']) for p in packets):
                winners.append(sequence)
    assert oracle_attempts == 195
    minimum = min(map(len, winners))
    minima = [list(s) for s in winners if len(s) == minimum]
    result = investigate_ordered(ordered_run)
    assert result['ordered_sequence'] in minima
    seq = result['ordered_sequence']
    wrong = result['reverse_sequence']
    extra = result['strict_superset_sequence']
    leaf = result['leaf_substitution_comparison']
    ordered_result = {
        'oracle_budget': 195,
        'oracle_actual_executions': oracle_attempts,
        'successful_sequences': len(winners),
        'oracle_minimum_count': minimum,
        'oracle_minimal_sequences': minima,
        'bounded_ordered_search': score(seq, True, minimum),
        'bounded_search_executions': result['executions'],
        'leaf_baseline': score(leaf['substitutions'], leaf['state'] == 'SUCCESS', minimum),
        'reverse_counterexample': {'sequence': wrong, 'feasible': False},
        'strict_superset_counterexample': {'sequence': extra, 'feasible': False},
        'reset_digest': result['baseline_reset_sha256'],
        'scope': 'Exhaustive distinct actions in four-transition owned stateful fixture only.',
    }
    return {
        'scope': 'Fixed local synthetic schedules and deliberately degraded telemetry; no field causal accuracy.',
        'seeded_cases': seeded,
        'degraded_observability': degraded,
        'ordered_oracle': ordered_result,
        'metric_contract': {
            'count_regret': 'feasible intervention count minus known fixture oracle count; null if infeasible or abstained',
            'blast_radius_proxy': 'distinct touched fixture services and route groups, not measured real system blast radius',
            'local_execution_cost': 'all repeated candidate calls count toward fixed budget; independent oracle probes separately counted',
        },
        'limitations': 'No production causal proof; healthy/partial/mixed outcomes abstain where evidence insufficient. Leaf baseline strong for visible independent faults, no global superiority.',
    }


def main():
    with Cluster() as cluster:
        result = evaluate(cluster)
    p = Path(__file__).parent / 'evidence' / 'formal-eval.json'
    p.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
