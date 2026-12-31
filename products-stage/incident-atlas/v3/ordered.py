"""Non-monotone stateful fixture: bounded ordered search, no arbitrary external action."""

from itertools import permutations
from diagnosis import collect_attempt, review_signals, wilson

REGISTRY = ('s02', 's04', 's07', 's14')


def investigate_ordered(run, repeats=3, max_executions=180):
    if (
        type(repeats) is not int
        or repeats != 3
        or type(max_executions) is not int
        or not 3 <= max_executions <= 300
    ):
        raise ValueError('bounded ordered fixture only')
    groups = []
    count = 0
    reset = None
    examples = {}

    def classify(seq):
        nonlocal count, reset
        if count + repeats > max_executions:
            raise RuntimeError('ordered execution budget exhausted')
        trials = []
        for k in range(repeats):
            count += 1
            packet, summary = collect_attempt(run, tuple(seq), k)
            trials.append(summary)
            if reset is None:
                reset = summary['reset_sha256']

            if packet is not None and not seq and 'baseline' not in examples:
                examples['baseline'] = packet
            if (
                packet is not None
                and seq == ('s02', 's04', 's14')
                and 'verification' not in examples
            ):
                examples['verification'] = packet
        valid = all(t['reset_sha256'] == reset and t['complete'] for t in trials)
        successes = sum(
            t['complete'] and t['reset_sha256'] == reset and t['failed_routes'] == 0 for t in trials
        )
        state = (
            'REVIEW'
            if not valid
            else 'SUCCESS' if successes == repeats else 'FAILURE' if successes == 0 else 'UNCERTAIN'
        )
        groups.append(
            {
                'repairs': list(seq),
                'successes': successes,
                'repeats': repeats,
                'success_rate': successes / repeats,
                'wilson95_descriptive': wilson(successes, repeats),
                'state': state,
                'trials': trials,
            }
        )
        if not valid:
            raise RuntimeError('visibility or baseline reset failure')
        if state == 'UNCERTAIN':
            raise RuntimeError('mixed ordered outcomes')
        return state

    base = {
        'scope': 'Ordered local stateful fixture transitions only; no production actions. Finite distinct sequence registry.',
        'repeats': repeats,
        'max_executions': max_executions,
        'one_minimal': [],
        'order_sensitive': True,
    }
    try:
        if classify(()) != 'FAILURE':
            raise RuntimeError('expected fixture failure absent')
        leaves = sorted({v for t in groups[0]['trials'] for v in t['leaf_baseline']})
        if leaves and set(leaves) <= set(REGISTRY):
            base['leaf_substitution_comparison'] = {
                'substitutions': leaves,
                'state': classify(tuple(leaves)),
                'executions': repeats,
                'substitution_count': len(leaves),
                'note': 'Order uses sorted observed leaves only; no actual production risk claim.',
            }
        winner = None
        for n in range(1, len(REGISTRY) + 1):
            for seq in permutations(REGISTRY, n):
                if classify(seq) == 'SUCCESS':
                    winner = seq
                    break
            if winner:
                break
        if not winner:
            raise RuntimeError('no supported sequence reproduced success')
        # Re-run successful exact sequence, wrong order and a harmful extra transition.
        if classify(winner) != 'SUCCESS':
            raise RuntimeError('fresh sequence not reproduced')
        wrong = tuple(reversed(winner))
        extra = winner + ('s07',) if 's07' not in winner else None
        wrong_state = classify(wrong)
        extra_state = classify(extra) if extra else 'NOT_TESTED'
        if wrong_state != 'FAILURE' or extra_state != 'FAILURE':
            raise RuntimeError('nonmonotone witness not established')
        return {
            **base,
            'status': 'REPEATED_ORDERED_SEQUENCE',
            'one_minimal': list(winner),
            'ordered_sequence': list(winner),
            'reverse_sequence': list(wrong),
            'reverse_state': wrong_state,
            'strict_superset_sequence': list(extra),
            'strict_superset_state': extra_state,
            'baseline_reset_sha256': reset,
            'executions': count,
            'baseline': groups[0],
            'trial_groups': groups,
            'representative_packets': examples,
            'ordering_scope': 'Shortest distinct-action sequence in this four-transition registry after all shorter candidates failed, not a global recovery proof. Repeated actions and real systems not modeled.',
        }
    except RuntimeError as err:
        return {
            **base,
            'status': 'REVIEW',
            'reason': str(err),
            'missing_signals': review_signals(groups, str(err)),
            'executions': count,
            'baseline': groups[0] if groups else None,
            'trial_groups': groups,
            'representative_packets': examples,
        }
