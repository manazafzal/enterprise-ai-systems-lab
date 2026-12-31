"""As-of public incident attribution review. Not automated root cause discovery."""

from datetime import datetime, timezone
import json
import re
from pathlib import Path

DATA = Path(__file__).with_name('data') / 'public-incidents.json'
CLASSES = (
    'SHARED_CONTROL_PLANE',
    'REGIONAL_NETWORK_CAPACITY',
    'INDEPENDENT_PRODUCT',
    'OTHER_UNKNOWN',
)


def ts(value):
    if not isinstance(value, str) or not re.fullmatch(
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z', value
    ):
        raise ValueError('UTC timestamp required')
    try:
        d = datetime.fromisoformat(value[:-1] + '+00:00')
    except ValueError as err:
        raise ValueError('invalid timestamp') from err
    return d


def review(incident, as_of):
    cutoff = ts(as_of)
    if not isinstance(incident, dict) or any(
        not isinstance(incident.get(k), str) or not incident[k].strip()
        for k in ('id', 'source_url')
    ):
        raise ValueError('incident identity and source required')
    rows = incident.get('observations')
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError('bounded observation list required')
    seen = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            'id',
            'published_at',
            'kind',
            'phase',
            'signal_group',
            'scope',
            'asserted_class',
            'summary',
        }:
            raise ValueError('exact observation schema required')
        if any(
            not isinstance(row[k], str) or not row[k].strip()
            for k in ('id', 'signal_group', 'summary')
        ):
            raise ValueError('nonempty observation identity, group and summary required')
        if row['id'] in seen:
            raise ValueError('unique observation IDs required')
        if row['kind'] not in ('SYMPTOM', 'DEPENDENCY', 'RECOVERY', 'ATTRIBUTION') or row[
            'scope'
        ] not in ('global', 'regional'):
            raise ValueError('unknown observation')
        if row['phase'] not in (
            'INITIAL',
            'MITIGATION',
            'RESIDUAL',
            'RECOVERED',
            'PRELIMINARY',
            'FINAL',
        ):
            raise ValueError('unknown phase')
        if row['asserted_class'] not in (None, *CLASSES) or (row['kind'] == 'ATTRIBUTION') != (
            row['asserted_class'] is not None
        ):
            raise ValueError('invalid attribution')
        if (row['kind'] == 'ATTRIBUTION') != (row['phase'] in ('PRELIMINARY', 'FINAL')):
            raise ValueError('attribution phase inconsistent with observation kind')
        ts(row['published_at'])
        seen[row['id']] = row
    current = sorted(
        [r for r in rows if ts(r['published_at']) <= cutoff],
        key=lambda r: (ts(r['published_at']), r['id']),
    )
    explicit = [r for r in current if r['kind'] == 'ATTRIBUTION']
    classes = {x['asserted_class'] for x in explicit}
    scope = {r['scope'] for r in current}
    baseline = (
        'SHARED_CONTROL_PLANE'
        if scope == {'global'}
        else 'REGIONAL_NETWORK_CAPACITY' if scope == {'regional'} else None
    )
    # Repeated public status reports from the same provider are correlated;
    # each signal group is counted once, never treated as independent samples.
    groups = sorted({r['signal_group'] for r in current})
    candidates = [
        {
            'class': h,
            'state': 'PROVIDER_ATTRIBUTED' if h in classes else 'NOT_ESTABLISHED',
            'witness_ids': [r['id'] for r in explicit if r['asserted_class'] == h],
        }
        for h in CLASSES
    ]
    status = 'REVIEW'
    selected = None
    missing_signals = []
    if not current:
        reason = 'No public evidence yet at cutoff.'
        missing_signals = ['published_observation', 'explicit_provider_attribution']
    elif len(classes) > 1:
        reason = 'Conflicting explicit attributions require human review.'
        missing_signals = ['reconciled_provider_attribution']
    elif not classes:
        reason = 'Correlated symptoms/recovery alone cannot establish a cause.'
        missing_signals = ['explicit_provider_attribution']
    else:
        selected = next(iter(classes))
        status = (
            'PROVIDER_FINAL_ATTRIBUTION'
            if any(r['phase'] == 'FINAL' for r in explicit)
            else 'PROVIDER_PRELIMINARY_ATTRIBUTION'
        )
        reason = 'Provider reported this broad attribution; independent causation not proven.'
    return {
        'incident': incident['id'],
        'as_of': as_of,
        'status': status,
        'attribution': selected,
        'reason': reason,
        'missing_signals': missing_signals,
        'source_url': incident['source_url'],
        'visible_observations': current,
        'correlated_signal_groups': groups,
        'candidate_hypotheses': candidates,
        'naive_scope_baseline': baseline,
        'no_future_rows': True,
        'independent_causal_validation': False,
        'provider_claim_only': True,
    }


def load():
    return json.loads(DATA.read_text())['incidents']


def evaluate_all():
    output = []
    for item in load():
        for row in item['observations']:
            output.append(review(item, row['published_at']))
    return output


if __name__ == '__main__':
    x = evaluate_all()
    print(json.dumps(x, indent=2))
