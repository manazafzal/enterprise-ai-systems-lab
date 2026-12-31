"""Deterministic operator-style scenario campaign, entirely within local owned fixtures.

Run from v3 with the pinned requirements installed:
  python tests/scenario_campaign.py --output /tmp/atlas-cases.jsonl
Each row includes the actual logical input, independent expected result, and observed
result. A record represents a scenario, not a single assertion or human participant.
"""

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import random
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cluster import Cluster, ROUTES, SERVICES
from diagnosis import inspect, investigate
from ordered import investigate_ordered, REGISTRY
from retrospective import review

SEED = 271828
rng = random.Random(SEED)
records = []
seen = set()


def hash_input(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def check(family, description, data, expected, execute):
    signature = hash_input([family, data])
    assert signature not in seen, ('duplicate scenario', family, data)
    seen.add(signature)
    started = monotonic()
    evidence = None
    try:
        actual = execute()
        if isinstance(actual, tuple):
            actual, evidence = actual
    except Exception as err:
        actual = {'exception': type(err).__name__, 'message': str(err)}
        if expected == {'exception': 'ValueError'} and isinstance(err, ValueError):
            actual = {'exception': 'ValueError'}
    records.append(
        {
            'case_id': f'IA-{len(records)+1:04d}',
            'family': family,
            'description': description,
            'input_sha256': signature,
            'input': data,
            'expected': expected,
            'actual': actual,
            'pass': actual == expected,
            'elapsed_ms': round((monotonic() - started) * 1000, 3),
        }
    )
    if evidence is not None:
        records[-1]['observed_evidence'] = evidence


def expected_paths(faults):
    """Independent imperative request-path specification for the linear routes."""
    paths, leaves, failures = [], [], 0
    for route in ROUTES:
        path = []
        for service in route:
            path.append(service)
            if service in faults:
                leaves.append(service)
                failures += 1
                break
        paths.append(path)
    return paths, sorted(leaves), failures


def packet(faults=(), *, trial='operator-local', reverse=False):
    """Construct collector records from an independent path oracle, not production code."""
    paths, leaves, _ = expected_paths(set(faults))
    spans, outcomes = [], []
    for i, path in enumerate(paths):
        failed = path[-1] in leaves
        outcomes.append(
            {
                'route': path[0],
                'status': (500 if len(path) == 1 else 503) if failed else 200,
                'visited': path,
            }
        )
        for j, service in enumerate(path):
            attrs = {
                'atlas.fixture_trial': trial,
                'http.response.status_code': (
                    (500 if j == len(path) - 1 else 503) if failed else 200
                ),
            }
            if failed:
                attrs['atlas.error_kind'] = (
                    'local_validation' if j == len(path) - 1 else 'dependency'
                )
            spans.append(
                {
                    'service': service,
                    'trace_id': f'{i+1:032x}',
                    'span_id': f'{SERVICES.index(service)+1:016x}',
                    'parent_id': f'{SERVICES.index(path[j-1])+1:016x}' if j else None,
                    'start_ns': 100 + i * 100 + j,
                    'end_ns': 190 + i * 100 - j,
                    'status': 'ERROR' if failed else 'OK',
                    'attributes': attrs,
                }
            )
    if reverse:
        spans.reverse()
        outcomes.reverse()
    return {
        'trial': trial,
        'outcomes': outcomes,
        'spans': spans,
        'emitted_count': len(spans),
        'elapsed_ms': 1.25,
        'reset_verified': True,
        'reset_sha256': 'frozen-baseline',
        'final_state_sha256': 'frozen-baseline',
        'transitions': [],
    }


def summarize(packet):
    result = inspect(packet)
    return {k: result[k] for k in ('complete', 'failed_routes', 'leaf_baseline')}


def healthy_expected(faults=()):
    _, leaves, failed = expected_paths(set(faults))
    return {'complete': True, 'failed_routes': failed, 'leaf_baseline': leaves}


def real_processes():
    """100 physical loopback probes, with real HTTP and OpenTelemetry SDK spans."""
    pairs = list(combinations(SERVICES, 2))
    live_rng = random.Random(SEED + 1)
    cross = [p for p in pairs if int(p[0][1:]) // 5 != int(p[1][1:]) // 5]
    same = [p for p in pairs if int(p[0][1:]) // 5 == int(p[1][1:]) // 5]
    with Cluster() as cluster:
        for mode, cases in [
            ('single interruption', [(s,) for s in SERVICES]),
            (
                'masked downstream or parallel faults',
                live_rng.sample(same, 20) + live_rng.sample(cross, 20),
            ),
            ('known-good substitution', [(s,) for s in SERVICES]),
            ('missing collector export', [(s,) for s in SERVICES]),
        ]:
            for services in cases:
                faults = () if mode == 'missing collector export' else services
                repairs = services if mode == 'known-good substitution' else ()
                mask = services if mode == 'missing collector export' else ()
                data = {'faults': faults, 'repairs': repairs, 'missing_exports': mask}
                expected = healthy_expected(set(faults) - set(repairs))
                if mask:
                    expected = {'complete': False}

                def perform():
                    raw = cluster.runner(faults, mask=mask)(repairs, 0)
                    got = summarize(raw)
                    return ({'complete': got['complete']} if mask else got), raw

                check(
                    'real_process/' + mode,
                    'Owned 20-process HTTP fixture: ' + mode,
                    data,
                    expected,
                    perform,
                )


def collector_cases():
    mutations = {
        'collector_dropped_span': lambda p, s: p['spans'].remove(s),
        'duplicate_export': lambda p, s: p['spans'].append(deepcopy(s)),
        'wrong_trial_label': lambda p, s: s['attributes'].__setitem__(
            'atlas.fixture_trial', 'previous-trial'
        ),
        'parent_from_another_stage': lambda p, s: s.__setitem__('parent_id', 'f' * 16),
        'backwards_clock': lambda p, s: s.__setitem__('end_ns', s['start_ns'] - 1),
        'status_disagrees': lambda p, s: s.__setitem__('status', 'ERROR'),
        'unknown_service_label': lambda p, s: s.__setitem__('service', 'unknown-collector-label'),
        'wrong_emitted_count': lambda p, s: p.__setitem__('emitted_count', p['emitted_count'] + 1),
        'reused_trace_context': lambda p, s: None,  # applied to the whole route below
        'empty_span_identifier': lambda p, s: s.__setitem__('span_id', ''),
        'negative_clock_origin': lambda p, s: [
            x.update(start_ns=x['start_ns'] - 1000, end_ns=x['end_ns'] - 1000)
            for x in p['spans']
            if x['trace_id'] == s['trace_id']
        ],
        'http_status_disagrees': lambda p, s: s['attributes'].__setitem__(
            'http.response.status_code', 503
        ),
        'broken_state_transition': lambda p, s: p['transitions'].append(
            {'before_sha256': 'old-state', 'after_sha256': 'new-state'}
        ),
        'reset_not_confirmed': lambda p, s: p.__setitem__('reset_verified', False),
        'unexpected_final_state': lambda p, s: p.__setitem__('final_state_sha256', 'other-state'),
        'absent_route_summary': lambda p, s: p['outcomes'].pop(int(s['service'][1:]) // 5),
    }
    for mutation, edit in mutations.items():
        for slot, service in enumerate(SERVICES):
            # Change one target span in an otherwise clean incident; vary ordering
            # and route as well as a benign interruption on a different route for
            # globally scoped controls (which otherwise have no selected-span target).
            fault = (SERVICES[(slot + 5) % 20],)
            raw = packet(fault, reverse=bool(slot % 2))
            span = next(s for s in raw['spans'] if s['service'] == service)
            edit(raw, span)
            if mutation == 'reused_trace_context':
                # Update all spans of the selected route, not just one child.
                # Two roots now share a trace ID while individual parent links stay sound.
                route = ROUTES[slot // 5]
                for s in raw['spans']:
                    if s['service'] in route:
                        s['trace_id'] = f'{(slot//5+1)%4+1:032x}'
            check(
                'collector/' + mutation,
                'Collector/operator integrity issue at ' + service,
                {'target': service, 'packet': raw},
                {'complete': False},
                lambda raw=raw: {'complete': inspect(raw)['complete']},
            )
    for slot, service in enumerate(SERVICES):
        for state in ('single_fault', 'masked_downstream'):
            faults = (service,) if state == 'single_fault' else (service, SERVICES[(slot + 1) % 20])
            raw = packet(faults, reverse=bool(slot % 2))
            check(
                'collector/control_' + state,
                'Valid exports in nonchronological arrival order',
                raw,
                healthy_expected(faults),
                lambda raw=raw: summarize(raw),
            )


def aggregate(result, calls):
    return {
        'status': result['status'],
        'repairs': result.get('one_minimal', []),
        'ledger_consistent': result['executions']
        == len(calls)
        == sum(len(g['trials']) for g in result.get('trial_groups', [])),
        'budget_respected': result['executions'] <= result['max_executions'],
    }


def check_investigate(mode, faults, allowed, budget, *, repeats=3, disturb=None, expected=None):
    data = {
        'faults': faults,
        'allowed': allowed,
        'budget': budget,
        'repeats': repeats,
        'disturb': disturb,
    }

    def execute():
        calls = []

        def local_run(repairs, repeat):
            calls.append((repairs, repeat))
            residual = set(faults) - set(repairs)
            if disturb and disturb[0] == 'flaky' and repeat == disturb[1]:
                residual.clear()
            p = packet(residual, reverse=bool(repeat % 2))
            if disturb and disturb[0] == 'drop' and repeat == disturb[1]:
                p['spans'].pop()
            if disturb and disturb[0] == 'reset' and repeat == disturb[1]:
                p['reset_sha256'] = p['final_state_sha256'] = 'drifted-state'
            if disturb and disturb[0] == 'timeout' and repeat == disturb[1]:
                raise TimeoutError('operator probe timed out')
            return p

        out = investigate(local_run, allowed=allowed, repeats=repeats, max_executions=budget)
        return aggregate(out, calls)

    verdict = expected or 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE'
    successful = verdict == 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE'
    check(
        'investigation/' + mode,
        'Independent synthetic route model: ' + mode,
        data,
        {
            'status': verdict,
            'repairs': sorted(faults) if successful else [],
            'ledger_consistent': True,
            'budget_respected': True,
        },
        execute,
    )


def investigations():
    pairs = list(combinations(SERVICES, 2))
    for idx, pair in enumerate(rng.sample(pairs, 80)):
        allowed = tuple(sorted(set(pair) | {SERVICES[(idx + 7) % 20], SERVICES[(idx + 11) % 20]}))
        check_investigate('masked_or_parallel_repair', pair, allowed, 180, repeats=3 + idx % 3)
    for idx, service in enumerate(SERVICES):
        for variant in range(3):
            allowed = (SERVICES[(idx + variant + 1) % 20], SERVICES[(idx + variant + 5) % 20])
            check_investigate(
                'no_authorized_fixture_substitute', (service,), allowed, 180, expected='REVIEW'
            )
    for idx, service in enumerate(SERVICES):
        for repeat in range(3):
            check_investigate(
                'intermittent_error',
                (service,),
                SERVICES[:],
                180,
                disturb=('flaky', repeat),
                expected='REVIEW',
            )
    for idx, service in enumerate(SERVICES):
        for budget in (3, 6):
            check_investigate(
                'timeboxed_operator', (service,), SERVICES[:], budget, expected='REVIEW'
            )
    for idx, service in enumerate(SERVICES):
        for kind in ('drop', 'reset', 'timeout'):
            check_investigate(
                'collector_' + kind,
                (service,),
                SERVICES[:],
                180,
                disturb=(kind, idx % 3),
                expected='REVIEW',
            )
    # 300 cases above; 40 finite ordered-plan checks under realistic constraints.
    for i, (mode, limit) in enumerate(
        [
            (mode, limit)
            for mode in ('wrong_trial', 'missing', 'reset', 'timeout', 'stable')
            for limit in (3, 6, 9, 12, 15, 18, 21, 180)
        ]
    ):

        def execute():
            calls = []

            def local_run(actions, repeat):
                calls.append((actions, repeat))
                ready = [False, False, False]
                for action in actions:
                    if action == 's02':
                        ready[0] = True
                    if action == 's04':
                        ready[1] = ready[0]
                    if action == 's14':
                        ready[2] = all(ready[:2])
                    if action == 's07':
                        ready[1:] = [False, False]
                faults = {s for s, v in zip(('s02', 's04', 's14'), ready) if not v}
                p = packet(faults, reverse=bool(repeat % 2))
                if repeat == 1 and mode == 'missing':
                    p['spans'].pop()
                if repeat == 1 and mode == 'wrong_trial':
                    p['spans'][0]['attributes']['atlas.fixture_trial'] = 'stale-trial'
                if repeat == 1 and mode == 'reset':
                    p['reset_sha256'] = p['final_state_sha256'] = 'drifted-state'
                if repeat == 1 and mode == 'timeout':
                    raise TimeoutError('owned probe interrupted')
                return p

            return aggregate(investigate_ordered(local_run, max_executions=limit), calls)

        success = mode == 'stable' and limit == 180
        check(
            'ordered/' + mode,
            'Bounded ordered state-dependent recovery with fresh reset',
            {'mode': mode, 'budget': limit},
            {
                'status': 'REPEATED_ORDERED_SEQUENCE' if success else 'REVIEW',
                'repairs': ['s02', 's04', 's14'] if success else [],
                'ledger_consistent': True,
                'budget_respected': True,
            },
            execute,
        )


def retrospective_cases():
    classes = (
        'SHARED_CONTROL_PLANE',
        'REGIONAL_NETWORK_CAPACITY',
        'INDEPENDENT_PRODUCT',
        'OTHER_UNKNOWN',
    )
    modes = (
        'no_publication',
        'symptoms_only',
        'preliminary',
        'final',
        'conflict',
        'future_conflict',
        'correlated_repeats',
        'same_timestamp_order',
        'malformed_signal',
        'mislabelled_attribution_phase',
    )
    for mode in modes:
        for i in range(40):
            cls = classes[i % 4]
            other = classes[(i + 1 + i // 4 % 3) % 4]
            scope = ('regional', 'global')[(i // 2) % 2]
            origin = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=i // 4)

            def stamp(seconds):
                return (
                    (origin + timedelta(seconds=seconds))
                    .isoformat(timespec='milliseconds')
                    .replace('+00:00', 'Z')
                )

            def row(
                key,
                seconds,
                kind='SYMPTOM',
                phase='INITIAL',
                group='customer-impact',
                attribution=None,
            ):
                return {
                    'id': key,
                    'published_at': stamp(seconds),
                    'kind': kind,
                    'phase': phase,
                    'signal_group': group,
                    'scope': scope,
                    'asserted_class': attribution,
                    'summary': 'Fictional operations notice; no actual provider cause claimed.',
                }

            count = 1 + i // 8
            obs = [row(f'N{j:02}', j) for j in range(count)]
            obs.append(row('R', 10, 'RECOVERY', 'MITIGATION', 'recovery'))
            a = row('P', 20, 'ATTRIBUTION', 'PRELIMINARY', 'provider-report', cls)
            final = row('F', 30, 'ATTRIBUTION', 'FINAL', 'provider-report', cls)
            conflict = row('C', 40, 'ATTRIBUTION', 'FINAL', 'distinct-report', other)
            obs.extend([a, final])
            cutoff = 31
            status = 'PROVIDER_FINAL_ATTRIBUTION'
            attribution = cls
            if mode == 'no_publication':
                cutoff = -1
                status = 'REVIEW'
                attribution = None
            if mode == 'symptoms_only':
                cutoff = 19
                status = 'REVIEW'
                attribution = None
            if mode == 'preliminary':
                cutoff = 20
                status = 'PROVIDER_PRELIMINARY_ATTRIBUTION'
            if mode == 'conflict':
                obs.append(conflict)
                cutoff = 40
                status = 'REVIEW'
                attribution = None
            if mode == 'future_conflict':
                obs.append(conflict)
            if mode == 'correlated_repeats':
                obs.extend(
                    row(f'X{k:02}', 11 + k, 'RECOVERY', 'RESIDUAL', 'recovery')
                    for k in range(count)
                )
                cutoff = 19
                status = 'REVIEW'
                attribution = None
            if mode == 'same_timestamp_order':
                final['published_at'] = a['published_at']
                cutoff = 20
            if mode == 'malformed_signal':
                obs[0]['signal_group'] = [None, '', {}, 7][i % 4]
            if mode == 'mislabelled_attribution_phase':
                a['phase'] = ('INITIAL', 'MITIGATION', 'RESIDUAL', 'RECOVERED')[i % 4]
            rng.shuffle(obs)
            incident = {
                'id': 'fictional-operator-notices',
                'source_url': 'urn:local:synthetic:operator-notices',
                'observations': obs,
            }
            data = {'incident': incident, 'as_of': stamp(cutoff)}
            # ISO timestamps from one origin, standard fixed-width representation;
            # expected visibility ordered independently by generated publication strings.
            visible = sorted(
                [r for r in obs if r['published_at'] <= data['as_of']],
                key=lambda r: (r['published_at'], r['id']),
            )
            malformed = mode in ('malformed_signal', 'mislabelled_attribution_phase')
            expected = (
                {'exception': 'ValueError'}
                if malformed
                else {
                    'status': status,
                    'attribution': attribution,
                    'visible_ids': [r['id'] for r in visible],
                    'groups': sorted({r['signal_group'] for r in visible}),
                    'independent_causal_validation': False,
                }
            )

            def execute():
                result = review(incident, data['as_of'])
                return {
                    'status': result['status'],
                    'attribution': result['attribution'],
                    'visible_ids': [r['id'] for r in result['visible_observations']],
                    'groups': result['correlated_signal_groups'],
                    'independent_causal_validation': result['independent_causal_validation'],
                }

            check(
                'notice/' + mode,
                'As-of review of fictional incident handoff: ' + mode,
                data,
                expected,
                execute,
            )


def public_notice_replays():
    """64 as-of replays from the two existing real public provider timelines.

    Metadata are sourced by the existing repository, not fresh telemetry. Missing
    notice scenarios alter the normalized copy and remain explicitly reconstructed.
    The oracle freezes known public preliminary/final row IDs independently.
    """
    source = Path(__file__).resolve().parents[1] / 'data' / 'public-incidents.json'
    dataset = json.loads(source.read_text())
    mapping = {
        'gcp-2025-06-12': ('SHARED_CONTROL_PLANE', {'j-07', 'j-08'}, {'j-08'}),
        'gcp-2026-08-20': ('REGIONAL_NETWORK_CAPACITY', {'a-06', 'a-07', 'a-08'}, {'a-08'}),
    }
    dataset_hash = sha256(source.read_bytes()).hexdigest()
    for original in dataset['incidents']:
        cls, explicit, final = mapping[original['id']]
        for row in original['observations']:
            for mode in (
                'before_publication',
                'exact_publication',
                'after_publication',
                'selected_notice_missing',
            ):
                item = deepcopy(original)
                if mode == 'selected_notice_missing':
                    item['observations'] = [r for r in item['observations'] if r['id'] != row['id']]
                # Simulate ordinary out-of-order import independently of historical chronology.
                item['observations'].reverse()
                instant = datetime.fromisoformat(row['published_at'].replace('Z', '+00:00'))
                delta = {
                    'before_publication': -1,
                    'exact_publication': 0,
                    'after_publication': 1,
                    'selected_notice_missing': 0,
                }[mode]
                cutoff = instant + timedelta(milliseconds=delta)
                cutoff_text = cutoff.isoformat(timespec='milliseconds').replace('+00:00', 'Z')
                visible = [
                    r
                    for r in original['observations']
                    if datetime.fromisoformat(r['published_at'].replace('Z', '+00:00')) <= cutoff
                    and not (mode == 'selected_notice_missing' and r['id'] == row['id'])
                ]
                ids = [r['id'] for r in visible]
                known = bool(set(ids) & explicit)
                status = (
                    'PROVIDER_FINAL_ATTRIBUTION'
                    if set(ids) & final
                    else 'PROVIDER_PRELIMINARY_ATTRIBUTION' if known else 'REVIEW'
                )
                expected = {
                    'status': status,
                    'attribution': cls if known else None,
                    'visible_ids': ids,
                    'independent_causal_validation': False,
                }

                def execute():
                    result = review(item, cutoff_text)
                    return {
                        'status': result['status'],
                        'attribution': result['attribution'],
                        'visible_ids': [r['id'] for r in result['visible_observations']],
                        'independent_causal_validation': result['independent_causal_validation'],
                    }

                check(
                    'public_notice/' + mode,
                    'Historical public notice replay with explicit time boundary',
                    {
                        'source_dataset_sha256': dataset_hash,
                        'notice': row['id'],
                        'incident': item,
                        'as_of': cutoff_text,
                        'reconstruction': mode,
                    },
                    expected,
                    execute,
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument(
        '--skip-live', action='store_true', help='only offline families, useful during debugging'
    )
    args = parser.parse_args()
    if not args.skip_live:
        real_processes()
    collector_cases()
    investigations()
    retrospective_cases()
    public_notice_replays()
    assert len(records) == (1164 if args.skip_live else 1264)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w') as file:
        for record in records:
            file.write(json.dumps(record, sort_keys=True) + '\n')
    families = Counter(r['family'] for r in records)
    failures = Counter(r['family'] for r in records if not r['pass'])
    summary = {
        'total': len(records),
        'passed': sum(r['pass'] for r in records),
        'failed': sum(not r['pass'] for r in records),
        'unique_input_family_hashes': len(seen),
        'seed': SEED,
        'family_counts': dict(families),
        'failed_by_family': dict(failures),
        'local_real_process_cases': 0 if args.skip_live else 100,
        'public_notice_reconstructions': 64,
        'scope': 'Generated scenarios and reconstructions of two public historical incident timelines with independent expectation models; no human participants or live production telemetry.',
        'jsonl_sha256': sha256(args.output.read_bytes()).hexdigest(),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
