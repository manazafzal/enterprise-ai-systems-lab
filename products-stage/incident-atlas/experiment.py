"""Counterfactual minimal repair set, not a production RCA or fault-label predictor."""

from itertools import combinations
from atlas import digest, analyze
from sandbox import SERVICES

MAX_TRIALS = 64


def complete(packet):
    spans = packet['spans']
    m = packet['manifest']
    if len(spans) != m['emitted_count'] or digest(spans) != m['digest']:
        return False
    a = analyze(spans)
    return not a.get('visibility_issues') and a['trace_count'] == m['requests']


def summary(packet):
    spans = packet['spans']
    roots = [s for s in spans if s['parent_id'] is None]
    errs = [s for s in spans if s['status'] == 'ERROR']
    children = {(s['trace_id'], s['parent_id']) for s in errs}
    # Strong baseline: set of all failing leaf services, not just top ranked.
    leaf = sorted({s['service'] for s in errs if (s['trace_id'], s['span_id']) not in children})
    return {
        'failed_requests': sum(r['status'] == 'ERROR' for r in roots),
        'requests': len(roots),
        'leaf': leaf,
        'span_count': len(spans),
        'digest': digest(spans),
    }


def investigate(run, allowed=SERVICES):
    allowed = tuple(sorted(allowed))
    if len(set(allowed)) != len(allowed) or not set(allowed) <= set(SERVICES):
        raise ValueError('invalid intervention registry')
    original = run(())
    baseline = summary(original)
    if not complete(original):
        return {
            'status': 'REVIEW',
            'reason': 'collector visibility failure',
            'baseline': baseline,
            'minimal_repairs': [],
            'trials': [],
        }
    if baseline['failed_requests'] == 0:
        return {
            'status': 'NO_FAILURE_OBSERVED',
            'baseline': baseline,
            'minimal_repairs': [],
            'trials': [],
        }
    trials = []
    minimal = []
    # Search by size; supersets of already successful set are not inclusion-minimal.
    for n in range(1, len(allowed) + 1):
        for subset in combinations(allowed, n):
            if any(set(r) <= set(subset) for r in minimal):
                continue
            if len(trials) >= MAX_TRIALS:
                return {
                    'status': 'REVIEW',
                    'reason': 'budget exhausted',
                    'baseline': baseline,
                    'minimal_repairs': [],
                    'trials': trials,
                }
            packet = run(subset)
            s = summary(packet)
            ok = complete(packet)
            trials.append({'substitutions': subset, 'complete': ok, **s})
            if not ok:
                return {
                    'status': 'REVIEW',
                    'reason': 'counterfactual visibility failure',
                    'baseline': baseline,
                    'minimal_repairs': [],
                    'trials': trials,
                }
            if s['failed_requests'] == 0:
                minimal.append(subset)
    if not minimal:
        return {
            'status': 'REVIEW',
            'reason': 'available substitutes insufficient',
            'baseline': baseline,
            'minimal_repairs': [],
            'trials': trials,
        }
    # Require replay repeatability and minimality via actual removal of each member.
    for subset in minimal:
        a = run(subset)
        b = run(subset)
        if not complete(a) or not complete(b) or a != b or summary(a)['failed_requests']:
            return {
                'status': 'REVIEW',
                'reason': 'not reproducible',
                'baseline': baseline,
                'minimal_repairs': [],
                'trials': trials,
            }
        for x in subset:
            p = run(tuple(y for y in subset if y != x))
            if not complete(p) or not summary(p)['failed_requests']:
                return {
                    'status': 'REVIEW',
                    'reason': 'minimality not reproduced',
                    'baseline': baseline,
                    'minimal_repairs': [],
                    'trials': trials,
                }
    return {
        'status': 'REPRODUCED_INTERVENTION_SET',
        'baseline': baseline,
        'minimal_repairs': minimal,
        'trials': trials,
        'scope': 'inclusion-minimal known-good substitutions in this owned workload and available registry; not inferred causal proof or actual production remediation',
    }
