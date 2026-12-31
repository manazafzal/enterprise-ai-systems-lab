"""Budgeted repeated local intervention synthesis; never invokes real infrastructure."""

from cluster import SERVICES, ROUTES
from math import sqrt, ceil, isfinite
from hashlib import sha256
import json


class Review(Exception):
    pass


def wilson(k, n, z=1.95996398454):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    radius = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0, center - radius), 6), round(min(1, center + radius), 6)]


def unresolved_signals(issues):
    """Stable, actionable requirements, not inferred root-cause labels."""
    groups = {
        'complete_collector_packet': {'malformed_collector_packet', 'local_probe_unavailable'},
        'owned_reset_and_state_chain': {
            'baseline_reset_unverified',
            'broken_transition_continuity',
            'unexpected_state_change',
        },
        'complete_route_and_span_manifest': {
            'coverage_manifest_mismatch',
            'route_manifest_mismatch',
            'invalid_returned_route',
            'incomplete_success_route',
            'trace_route_mismatch',
            'unexpected_spans',
            'duplicate_span',
        },
        'valid_trace_identity_parentage_and_time': {
            'temporal_route_mismatch',
            'trace_context_reused_across_routes',
            'invalid_span',
            'unexpected_root_parent',
            'broken_w3c_context',
            'temporal_nesting',
        },
        'consistent_http_and_terminal_status': {
            'span_http_status_mismatch',
            'inconsistent_success',
            'unresolved_failure',
            'inconsistent_failure',
        },
    }
    return sorted(key for key, codes in groups.items() if set(issues) & codes)


def review_signals(records, reason):
    """Aggregate missing or contradictory evidence from every attempted trial."""
    signals = set()
    for group in records:
        for trial in group['trials']:
            signals.update(unresolved_signals(trial['issues']))
    observed_resets = {
        trial['reset_sha256']
        for group in records
        for trial in group['trials']
        if trial['reset_sha256'] is not None
    }
    if len(observed_resets) > 1:
        signals.add('consistent_repeated_baseline_reset')
    if 'mixed' in reason:
        signals.add('consistent_repeated_outcomes')
    if 'budget' in reason:
        signals.add('complete_bounded_verification_schedule')
    if not signals:
        signals.add('reproduced_recovery_and_minimality_evidence')
    return sorted(signals)


def incomplete(reason):
    # A failed attempt is evidence of uncertainty, never evidence of recovery.
    return {
        'complete': False,
        'issues': [reason],
        'missing_signals': unresolved_signals([reason]),
        'failed_routes': None,
        'leaf_baseline': [],
        'span_count': None,
        'elapsed_ms': None,
        'reset_sha256': None,
        'transition_count': None,
        'trace_sha256': None,
    }


def inspect(packet):
    """Withhold on malformed collector packets before temporal checks."""
    if not isinstance(packet, dict):
        return incomplete('malformed_collector_packet')
    try:
        for name in ('trial', 'reset_sha256', 'final_state_sha256'):
            if not isinstance(packet[name], str) or not packet[name]:
                raise ValueError(name)
        for name in ('outcomes', 'spans'):
            if not isinstance(packet[name], list):
                raise ValueError(name)
        if type(packet['emitted_count']) is not int or packet['emitted_count'] < 0:
            raise ValueError('emitted_count')
        if (
            type(packet['elapsed_ms']) not in (int, float)
            or not isfinite(packet['elapsed_ms'])
            or packet['elapsed_ms'] < 0
        ):
            raise ValueError('elapsed_ms')
        transitions = packet.get('transitions', [])
        if not isinstance(transitions, list):
            raise ValueError('transitions')
        for item in transitions:
            if not isinstance(item, dict) or not all(
                isinstance(item[k], str) for k in ('before_sha256', 'after_sha256')
            ):
                raise ValueError('transition')
        for o in packet['outcomes']:
            if (
                not isinstance(o, dict)
                or not isinstance(o['route'], str)
                or type(o['status']) is not int
            ):
                raise ValueError('outcome')
            if not isinstance(o['visited'], list) or not all(
                isinstance(v, str) for v in o['visited']
            ):
                raise ValueError('visited')
        for span in packet['spans']:
            if not isinstance(span, dict) or not all(
                isinstance(span[k], str) and span[k]
                for k in ('service', 'trace_id', 'span_id', 'status')
            ):
                raise ValueError('span')
            if span['parent_id'] is not None and (
                not isinstance(span['parent_id'], str) or not span['parent_id']
            ):
                raise ValueError('parent')
            if not isinstance(span['attributes'], dict) or any(
                type(span[k]) is not int or span[k] < 0 for k in ('start_ns', 'end_ns')
            ):
                raise ValueError('span fields')
        # Strict serialization also rejects nested non-finite values.
        json.dumps(packet, allow_nan=False)
        return _inspect(packet)
    except (KeyError, TypeError, ValueError, OverflowError):
        return incomplete('malformed_collector_packet')


def collect_attempt(run, repairs, repeat):
    """Keep the explicit failed attempt in the diagnostic ledger on ordinary I/O errors."""
    try:
        packet = run(repairs, repeat)
    except (OSError, ValueError, RuntimeError):
        return None, incomplete('local_probe_unavailable')
    summary = inspect(packet)
    if summary['issues'] == ['malformed_collector_packet']:
        return None, summary
    return packet, summary


def _inspect(packet):
    """Use independent returned path manifest + actual W3C parentage/time before decision."""
    outcomes, spans = packet['outcomes'], packet['spans']
    issues = []
    if packet.get('reset_verified') is not True:
        issues.append('baseline_reset_unverified')
    transitions = packet.get('transitions', [])
    previous = packet.get('reset_sha256')
    for item in transitions:
        if item['before_sha256'] != previous:
            issues.append('broken_transition_continuity')
        previous = item['after_sha256']
    if previous != packet.get('final_state_sha256'):
        issues.append('unexpected_state_change')
    if len(outcomes) != 4 or len(spans) != packet['emitted_count']:
        issues.append('coverage_manifest_mismatch')
    if len({(s['trace_id'], s['span_id']) for s in spans}) != len(spans):
        issues.append('duplicate_span')
    expected = {r[0]: r for r in ROUTES}
    known = {z for r in ROUTES for z in r}
    if len({x['route'] for x in outcomes}) != 4:
        issues.append('route_manifest_mismatch')
    leaf = []
    route_trace_ids = set()
    for o in outcomes:
        route = expected.get(o['route'])
        if (
            not route
            or not o['visited']
            or list(route[: len(o['visited'])]) != o['visited']
            or o['status'] not in (200, 500, 503)
        ):
            issues.append('invalid_returned_route')
            continue
        if o['status'] == 200 and tuple(o['visited']) != route:
            issues.append('incomplete_success_route')
        selected = [s for s in spans if s['service'] in route]
        if (
            not selected
            or set(s['service'] for s in selected) != set(o['visited'])
            or len(selected) != len(o['visited'])
        ):
            issues.append('trace_route_mismatch')
            continue
        ordered = sorted(selected, key=lambda x: x['start_ns'])
        if [s['service'] for s in ordered] != o['visited']:
            issues.append('temporal_route_mismatch')
        # Each independent owned HTTP request creates its own trace. Reusing the
        # root trace ID on another route is inconsistent collector evidence.
        trace_id = ordered[0]['trace_id']
        if trace_id in route_trace_ids:
            issues.append('trace_context_reused_across_routes')
        route_trace_ids.add(trace_id)
        for i, s in enumerate(ordered):
            if (
                s['service'] not in known
                or s['attributes'].get('atlas.fixture_trial') != packet['trial']
                or s['end_ns'] <= s['start_ns']
            ):
                issues.append('invalid_span')
            # Older normalized fixtures omit the optional HTTP semantic attribute.
            # When present, it must match the actual route outcome and error position.
            http_status = s['attributes'].get('http.response.status_code')
            expected_http = 200 if o['status'] == 200 else 500 if i == len(ordered) - 1 else 503
            if 'http.response.status_code' in s['attributes'] and (
                type(http_status) is not int or http_status != expected_http
            ):
                issues.append('span_http_status_mismatch')
            if i == 0:
                if s['parent_id'] is not None:
                    issues.append('unexpected_root_parent')
            else:
                p = ordered[i - 1]
                if s['parent_id'] != p['span_id'] or s['trace_id'] != p['trace_id']:
                    issues.append('broken_w3c_context')
                if not p['start_ns'] <= s['start_ns'] < s['end_ns'] <= p['end_ns']:
                    issues.append('temporal_nesting')
        if o['status'] == 200:
            if any(s['status'] != 'OK' for s in ordered):
                issues.append('inconsistent_success')
        else:
            if (
                ordered[-1]['status'] != 'ERROR'
                or ordered[-1]['attributes'].get('atlas.error_kind') != 'local_validation'
            ):
                issues.append('unresolved_failure')
            else:
                leaf.append(ordered[-1]['service'])
            if any(s['status'] != 'ERROR' for s in ordered):
                issues.append('inconsistent_failure')
    if sum(len(o['visited']) for o in outcomes) != len(spans):
        issues.append('unexpected_spans')
    return {
        'complete': not issues,
        'issues': sorted(set(issues)),
        'missing_signals': unresolved_signals(issues),
        # A partial packet may contain a real failure, but the complete route
        # count and candidate set are not established by incomplete evidence.
        'failed_routes': sum(o['status'] != 200 for o in outcomes) if not issues else None,
        'leaf_baseline': sorted(set(leaf)) if not issues else [],
        'span_count': len(spans),
        'elapsed_ms': packet['elapsed_ms'],
        'reset_sha256': packet['reset_sha256'],
        'transition_count': len(transitions),
        'trace_sha256': sha256(
            json.dumps(spans, sort_keys=True, separators=(',', ':')).encode()
        ).hexdigest(),
    }


def investigate(run, allowed=SERVICES, *, repeats=3, max_executions=180):
    if (
        len(allowed) > 20
        or len(set(allowed)) != len(allowed)
        or not set(allowed) <= set(SERVICES)
        or not allowed
    ):
        raise ValueError('invalid owned fixture registry')
    if (
        type(repeats) is not int
        or not 3 <= repeats <= 9
        or type(max_executions) is not int
        or not repeats <= max_executions <= 300
    ):
        raise ValueError('invalid execution budget or repeat count')
    allowed = tuple(sorted(allowed))
    records = []
    execution_count = 0
    examples = {}
    memo = {}
    base = {
        'scope': 'Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.',
        'repeats': repeats,
        'max_executions': max_executions,
        'baseline': None,
        'one_minimal': [],
    }

    def classify(repairs, force=False):
        nonlocal execution_count
        repairs = tuple(sorted(repairs))
        if not force and repairs in memo:
            return memo[repairs]
        if execution_count + repeats > max_executions:
            raise Review('execution budget exhausted including repeat and minimality checks')
        trial = []
        for repeat in range(repeats):
            execution_count += 1
            packet, summary = collect_attempt(run, repairs, repeat)
            trial.append(summary)
            if packet is not None and not repairs and 'baseline' not in examples:
                examples['baseline'] = packet
            if packet is not None and force and 'verification' not in examples:
                examples['verification'] = packet
        success = sum(z['complete'] and z['failed_routes'] == 0 for z in trial)
        result = {
            'repairs': list(repairs),
            'successes': success,
            'repeats': repeats,
            'success_rate': success / repeats,
            'wilson95_descriptive': wilson(success, repeats),
            'trials': trial,
            'state': (
                'REVIEW'
                if not all(z['complete'] for z in trial)
                else 'SUCCESS' if success == repeats else 'FAILURE' if success == 0 else 'UNCERTAIN'
            ),
        }
        records.append(result)
        if not all(z['complete'] for z in trial):
            raise Review('collector visibility failure')
        if len({z['reset_sha256'] for z in trial}) != 1:
            raise Review('inconsistent repeated baseline reset')
        if records[0]['trials'][0]['reset_sha256'] != trial[0]['reset_sha256']:
            raise Review('baseline changed between probes')
        if result['state'] == 'UNCERTAIN':
            raise Review('mixed repeated outcomes; human review required')
        memo[repairs] = result['state']
        return result['state']

    try:
        baseline_state = classify(())
        base['baseline'] = records[0]
        if baseline_state == 'SUCCESS':
            return {
                **base,
                'status': 'NO_FAILURE_OBSERVED',
                'executions': execution_count,
                'trial_groups': records,
                'representative_packets': examples,
            }
        observed_leaves = sorted(
            {v for t in base['baseline']['trials'] for v in t['leaf_baseline']}
        )
        if observed_leaves and set(observed_leaves) <= set(allowed):
            before = execution_count
            comparison = classify(observed_leaves)
            base['leaf_substitution_comparison'] = {
                'substitutions': observed_leaves,
                'state': comparison,
                'executions': execution_count - before,
                'substitution_count': len(observed_leaves),
                'note': 'Observed failing leaves substituted once per repeat; count is not a production risk metric.',
            }
        current = list(allowed)
        if classify(current) != 'SUCCESS':
            raise Review('available substitutes cannot restore all fixture routes')
        # Complement deletion with increasing granularity. Result is 1-minimal, not globally smallest.
        n = 2
        while len(current) >= 2:
            chunk = ceil(len(current) / n)
            reduced = False
            for start in range(0, len(current), chunk):
                candidate = current[:start] + current[start + chunk :]
                if classify(candidate) == 'SUCCESS':
                    current = candidate
                    n = max(2, n - 1)
                    reduced = True
                    break
            if not reduced:
                if n >= len(current):
                    break
                n = min(len(current), n * 2)
        if classify(current, force=True) != 'SUCCESS':
            raise Review('fresh final repeated validation failed')
        # Every deletion test is fresh and bounded. No monotonicity/causal assumptions in conclusion.
        for item in current:
            if classify([z for z in current if z != item], force=True) != 'FAILURE':
                raise Review('fresh one-minimal verification failed')
        return {
            **base,
            'status': 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE',
            'one_minimal': current,
            'executions': execution_count,
            'trial_groups': records,
            'representative_packets': examples,
        }
    except Review as exc:
        if records:
            base['baseline'] = records[0]
        return {
            **base,
            'status': 'REVIEW',
            'reason': str(exc),
            'missing_signals': review_signals(records, str(exc)),
            'executions': execution_count,
            'trial_groups': records,
            'representative_packets': examples,
        }
