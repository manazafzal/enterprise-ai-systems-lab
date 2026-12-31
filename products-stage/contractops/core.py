"""ContractOps: fictional post-signature renewal operator evidence; not legal advice."""

from datetime import date, timedelta
from hashlib import sha256
from collections import Counter
import math, json, re, time, os, tempfile
from pathlib import Path

VERSION = '1.1.0'
FIELDS = {'renewal', 'notice', 'owner'}
NOTICE = re.compile(r'(\d{1,3}) calendar days')
OWNER = re.compile(r'[A-Za-z][A-Za-z -]{0,39}')


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(x):
    return sha256(x if isinstance(x, bytes) else canonical(x)).hexdigest()


def dt(v):
    if not isinstance(v, str) or not re.fullmatch(r'\d{4}-\d\d-\d\d', v):
        raise ValueError('date')
    return date.fromisoformat(v)


def interval(v, lo, hi):
    return dt(lo) <= dt(v) and (hi is None or dt(v) < dt(hi))


def doc(
    tenant,
    contract,
    id,
    fields,
    valid='2026-01-01',
    known='2026-01-01',
    valid_to=None,
    known_to=None,
    groups=('procurement',),
    status='executed',
    supersedes=None,
):
    text = f'Fictional contract {contract}.\nDocument {id}.\n' + ''.join(
        f'{k}: {v}\n' for k, v in fields.items()
    )
    return {
        'tenant': tenant,
        'contract': contract,
        'id': id,
        'text': text,
        'sha256': sha256(text.encode()).hexdigest(),
        'valid_from': valid,
        'valid_to': valid_to,
        'known_from': known,
        'known_to': known_to,
        'groups': list(groups),
        'status': status,
        'supersedes': supersedes,
    }


BASE = {'renewal': '2027-03-31', 'notice': '60 calendar days', 'owner': 'Procurement'}
D = []


def add(c, id, fields, **kw):
    D.append(doc(kw.pop('tenant', 'demo'), c, id, fields, **kw))


for c in (
    'basic',
    'partial',
    'future',
    'draft',
    'conflict',
    'retro',
    'leap',
    'unsupported',
    'hidden',
    'revoked',
    'expired',
    'ownertransfer',
    'orphan',
    'scopewrong',
):
    add(
        c,
        c + '-base',
        (
            BASE.copy()
            if c != 'leap'
            else {'renewal': '2028-03-01', 'notice': '1 calendar days', 'owner': 'Ops'}
        ),
    )
add(
    'partial',
    'partial-amend',
    {'notice': '90 calendar days'},
    valid='2026-06-01',
    known='2026-06-04',
    supersedes='partial-base',
)
add(
    'future',
    'future-amend',
    {'renewal': '2028-03-31'},
    valid='2027-01-01',
    known='2026-06-01',
    supersedes='future-base',
)
add(
    'draft',
    'draft-amend',
    {'notice': '10 calendar days'},
    valid='2026-05-01',
    known='2026-05-01',
    status='draft',
    supersedes='draft-base',
)
add(
    'conflict',
    'conflict-a',
    {'notice': '30 calendar days'},
    valid='2026-06-01',
    known='2026-06-02',
    supersedes='conflict-base',
)
add(
    'conflict',
    'conflict-b',
    {'notice': '90 calendar days'},
    valid='2026-06-01',
    known='2026-06-03',
    supersedes='conflict-base',
)
add(
    'retro',
    'retro-old',
    {'notice': '30 calendar days'},
    valid='2026-03-01',
    known='2026-03-02',
    known_to='2026-09-01',
    supersedes='retro-base',
)
add(
    'retro',
    'retro-correction',
    {'notice': '120 calendar days'},
    valid='2026-03-01',
    known='2026-09-01',
    supersedes='retro-base',
)
add(
    'unsupported',
    'unsupported-a',
    {'notice': 'three business days before fiscal closing'},
    valid='2026-05-01',
    known='2026-05-02',
    supersedes='unsupported-base',
)
add(
    'hidden',
    'hidden-a',
    {'notice': '30 calendar days'},
    valid='2026-05-01',
    known='2026-05-01',
    groups=('legal',),
    supersedes='hidden-base',
)
add(
    'revoked',
    'revoked-a',
    {'owner': 'Finance'},
    valid='2026-05-01',
    known='2026-05-01',
    supersedes='revoked-base',
)
add(
    'expired',
    'expired-a',
    {'notice': '30 calendar days'},
    valid='2026-02-01',
    valid_to='2026-07-01',
    known='2026-02-01',
    supersedes='expired-base',
)
add(
    'ownertransfer',
    'ownertransfer-a',
    {'owner': 'Commercial Team'},
    valid='2026-04-01',
    known='2026-04-01',
    supersedes='ownertransfer-base',
)
add(
    'orphan',
    'orphan-a',
    {'notice': '30 calendar days'},
    valid='2026-04-01',
    known='2026-04-01',
    supersedes='missing-base',
)
add(
    'scopewrong',
    'scopewrong-a',
    {'notice': '30 calendar days'},
    valid='2026-04-01',
    known='2026-04-01',
    supersedes='basic-base',
)
add(
    'basic',
    'private-other',
    {'renewal': '2099-01-01', 'notice': '1 calendar days', 'owner': 'Secret Other Tenant'},
    tenant='other',
)
CONTRACTS = sorted({d['contract'] for d in D if d['tenant'] == 'demo'})
# Local trusted completeness registry is frozen independently from mutable retrieval rows.
# In production this must come from the authoritative CLM source/version inventory
# and authenticated scope, not be derived from the filtered search result.
# Each registered record binds content and ALL scope/version/ACL metadata.
from types import MappingProxyType

REGISTRY_DIGEST = 'e0a32fb613513db709e216488dc5e95d67e29ca2bc3e29817df5254bf20358d9'
try:
    registry_bytes = Path(__file__).with_name('source_registry.json').read_bytes()
    if digest(registry_bytes) != REGISTRY_DIGEST:
        raise ValueError('registry integrity')
    registry_body = json.loads(registry_bytes)
    REGISTRY = MappingProxyType(
        {
            (r['tenant'], r['contract']): tuple(tuple(x) for x in r['versions'])
            for r in registry_body['entries']
        }
    )
    REGISTRY_EPOCH = registry_body['epoch']
except (ValueError, OSError, KeyError, TypeError):
    REGISTRY = MappingProxyType({})
    REGISTRY_EPOCH = None
GENERIC_REVIEW = 'No authorized complete snapshot'


def complete_rows(contract, auth, v, k):
    key = (auth.get('tenant'), contract)
    expected = REGISTRY.get(key)
    if not expected:
        return None
    # Exact inventory verification precedes ACL/rank. No ID, count, existence or
    # explanatory detail about hidden revisions is returned to the caller.
    rows = [d for d in D if (d.get('tenant'), d.get('contract')) == key]
    try:
        inv = tuple(sorted((d['id'], digest(d)) for d in rows))
        if inv != expected:
            return None
        controlling = [
            d
            for d in rows
            if d['status'] == 'executed'
            and interval(v, d['valid_from'], d['valid_to'])
            and interval(k, d['known_from'], d['known_to'])
        ]
        if not controlling or any(not set(d['groups']) & set(auth['groups']) for d in controlling):
            return None
        return rows
    except (ValueError, TypeError, KeyError):
        return None


AUTH = {'tenant': 'demo', 'groups': ('procurement',), 'epoch': 1}


def valid_principal(auth):
    # The only omitted principal is the local fixture default. An explicitly
    # supplied malformed principal must never inherit fixture authorization.
    return (
        type(auth) is dict
        and set(auth) == {'tenant', 'groups', 'epoch'}
        and type(auth['tenant']) is str
        and type(auth['epoch']) is int
        and auth['epoch'] >= 1
        and type(auth['groups']) in (list, tuple)
        and all(type(group) is str and group for group in auth['groups'])
        and len(set(auth['groups'])) == len(auth['groups'])
    )


def tokenize(s):
    return re.findall(r'[a-z0-9]+', s.lower())


def rank(query, docs):
    t = [Counter(tokenize(d['text'])) for d in docs]
    length = [sum(c.values()) for c in t]
    avg = sum(length) / len(length) if length else 1
    out = []
    for i, d in enumerate(docs):
        s = 0.0
        for q in set(tokenize(query)):
            df = sum(q in c for c in t)
            tf = t[i][q]
            if tf:
                s += (
                    math.log(1 + (len(t) - df + 0.5) / (df + 0.5))
                    * tf
                    * 2.2
                    / (tf + 1.2 * (0.25 + 0.75 * length[i] / avg))
                )
        if s > 0:
            out.append({'id': d['id'], 'score': s})
    return sorted(out, key=lambda x: (-x['score'], x['id']))


def eligible(d, auth, v, k):
    return (
        d['tenant'] == auth['tenant']
        and bool(set(d['groups']) & set(auth['groups']))
        and d['status'] == 'executed'
        and interval(v, d['valid_from'], d['valid_to'])
        and interval(k, d['known_from'], d['known_to'])
    )


def extract(d):
    if sha256(d['text'].encode()).hexdigest() != d['sha256']:
        raise ValueError('hash mismatch')
    out = {}
    for m in re.finditer(r'^(renewal|notice|owner): (.+)$', d['text'], re.M):
        key = m.group(1)
        val = m.group(2)
        if key in out:
            raise ValueError('ambiguous duplicate field')
        # exact character spans; ASCII-only fictional corpus; byte offset also same.
        out[key] = {
            'value': val,
            'document': d['id'],
            'start': m.start(2),
            'end': m.end(2),
            'excerpt': val,
            'source_text': d['text'],
            'source_sha256': d['sha256'],
            'valid_from': d['valid_from'],
            'valid_to': d['valid_to'],
            'known_from': d['known_from'],
            'known_to': d['known_to'],
        }
    return out


def abstain(reason):
    return {
        'decision': 'REVIEW',
        'reason': reason,
        'fields': {},
        'citations': [],
        'graph': [],
        'retrieval': [],
    }


def solve(contract, v, k, today, auth=None, current_auth=None, baseline=None):
    auth = AUTH if auth is None else auth
    if not valid_principal(auth):
        return abstain(GENERIC_REVIEW)
    for x in (v, k, today):
        dt(x)
    if (
        auth.get('tenant') != 'demo'
        or 'procurement' not in auth.get('groups', ())
        or contract not in CONTRACTS
    ):
        return abstain('No authorized complete snapshot')
    snapshot = complete_rows(contract, auth, v, k)
    if snapshot is None:
        return abstain(GENERIC_REVIEW)
    docs = [d for d in snapshot if set(d['groups']) & set(auth['groups'])]
    # Both baseline modes use safe ACL; intentionally compare evidence semantics rather than leaking hidden documents.
    if baseline == 'latest':
        ordered = sorted(docs, key=lambda d: (d['known_from'], d['id']))
        docs = ordered[-1:]
    else:
        docs = [d for d in docs if eligible(d, auth, v, k)]
    if not docs:
        return abstain('No authorized complete snapshot')
    try:
        parsed = {d['id']: extract(d) for d in docs}
    except ValueError:
        return abstain('Unverifiable source')
    ranks = rank('renewal notice owner calendar days', docs)
    fields = {}
    edges = []
    if not baseline:
        ids = {d['id']: d for d in docs}
        # Each effective signed amendment must point to a visible existing parent in same contract and increasing time.
        for d in docs:
            p = d['supersedes']
            if p:
                if p not in ids or ids[p]['valid_from'] >= d['valid_from']:
                    return abstain('Amendment parent missing, outside scope, or non-increasing')
                edges.append({'from': p, 'to': d['id'], 'type': 'amends'})
        for f in FIELDS:
            candidates = [d for d in docs if f in parsed[d['id']]]
            if not candidates:
                continue

            def ancestors(d):
                found = set()
                p = d['supersedes']
                while p:
                    if p in found:
                        raise ValueError('cycle')
                    found.add(p)
                    p = ids[p]['supersedes']
                return found

            leaves = [
                d
                for d in candidates
                if not any(
                    d['id'] in ancestors(other) for other in candidates if other['id'] != d['id']
                )
            ]
            if len({parsed[d['id']][f]['value'] for d in leaves}) != 1:
                return abstain('Competing amendment branches: ' + f)
            fields[f] = parsed[sorted(leaves, key=lambda d: d['id'])[0]['id']][f]
    elif baseline == 'chronological':
        for d in sorted(docs, key=lambda d: (d['valid_from'], d['known_from'], d['id'])):
            fields.update(parsed[d['id']])
    else:
        fields = parsed[docs[0]['id']]
    if set(fields) != FIELDS:
        return abstain('Incomplete controlling clauses')
    try:
        renewal = dt(fields['renewal']['value'])
        m = NOTICE.fullmatch(fields['notice']['value'])
        if (
            not m
            or not 1 <= int(m.group(1)) <= 365
            or not OWNER.fullmatch(fields['owner']['value'])
        ):
            raise ValueError()
        deadline = renewal - timedelta(days=int(m.group(1)))
    except ValueError:
        return abstain('Unsupported notice semantics, date, or owner')
    # Recheck exact principal/epoch before citation delivery. Injection is only local test harness, not user API param.
    current = current_auth if current_auth is not None else auth
    if (
        not valid_principal(current)
        or current != auth
        or not all(set(d['groups']) & set(current['groups']) for d in docs)
        or complete_rows(contract, current, v, k) is None
    ):
        return abstain(GENERIC_REVIEW)
    days = (deadline - dt(today)).days
    edges.extend(
        {'from': f['document'], 'to': 'clause:' + key, 'type': 'supports'}
        for key, f in fields.items()
    )
    edges.extend(
        [
            {'from': 'clause:renewal', 'to': 'notice_deadline', 'type': 'date_dependency'},
            {'from': 'clause:notice', 'to': 'notice_deadline', 'type': 'offset_dependency'},
            {'from': 'clause:owner', 'to': 'notice_deadline', 'type': 'assigned_owner'},
        ]
    )
    status = (
        'NOTICE WINDOW PASSED'
        if days < 0
        else 'NOTICE DUE TODAY' if days == 0 else 'REVIEW UPCOMING' if days <= 30 else 'MONITOR'
    )
    return {
        'decision': status,
        'reason': 'Calendar arithmetic on fictional supported clauses; human verification required',
        'renewal': str(renewal),
        'notice_deadline': str(deadline),
        'days_to_notice': days,
        'owner': fields['owner']['value'],
        'fields': fields,
        'citations': list(fields.values()),
        'graph': edges,
        'retrieval': ranks,
        'scope': {'valid_at': v, 'known_at': k, 'as_of': today},
    }


def task_delta(contract, old_v, old_k, new_v, new_k, today, auth=None, current_auth=None):
    """Read-only proposed re-review; not a task mutation, no approval endpoint."""
    old = solve(contract, old_v, old_k, today, auth=auth, current_auth=current_auth)
    new = solve(contract, new_v, new_k, today, auth=auth, current_auth=current_auth)
    if old['decision'] == 'REVIEW' or new['decision'] == 'REVIEW':
        return {
            'decision': 'REVIEW',
            'reason': 'One or both snapshots require authorized human verification',
            'changes': [],
            'confirmers': [],
        }
    changes = []
    for field in ('renewal', 'notice', 'owner'):
        a, b = old['fields'][field], new['fields'][field]
        if a != b:
            changes.append(
                {
                    'field': field,
                    'old_value': a['value'],
                    'new_value': b['value'],
                    'old_evidence': a,
                    'new_evidence': b,
                    'value_changed': a['value'] != b['value'],
                }
            )
    deadline_changed = old['notice_deadline'] != new['notice_deadline']
    if not changes and not deadline_changed:
        return {'decision': 'NO_CHANGE', 'changes': [], 'confirmers': []}
    return {
        'decision': 'PROPOSE REVIEW ONLY',
        'changes': changes,
        'prior_task': {'owner': old['owner'], 'deadline': old['notice_deadline']},
        'proposed_task': {'owner': new['owner'], 'deadline': new['notice_deadline']},
        'deadline_changed': deadline_changed,
        'confirmers': list(dict.fromkeys(['Legal / Procurement', old['owner'], new['owner']])),
        'rule': 'Renewal minus literal calendar days; both owners acknowledge transfer when changed. No replacement task created.',
    }


# Authored expected labels independent of the resolver, family-disjoint dev and heldout contracts.
# Evaluation exact result tuple decision, deadline, owner. Query fields chosen manually and frozen.
CASES = [
    (
        'dev',
        'basic',
        '2026-12-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'basic',
        '2026-12-01',
        '2026-12-01',
        '2027-01-30',
        'NOTICE DUE TODAY',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'basic',
        '2026-12-01',
        '2026-12-01',
        '2027-02-01',
        'NOTICE WINDOW PASSED',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'partial',
        '2026-12-01',
        '2026-12-01',
        '2026-12-10',
        'REVIEW UPCOMING',
        '2026-12-31',
        'Procurement',
    ),
    (
        'dev',
        'partial',
        '2026-05-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'draft',
        '2026-12-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'future',
        '2026-12-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Procurement',
    ),
    (
        'dev',
        'future',
        '2027-01-01',
        '2026-12-01',
        '2027-01-01',
        'MONITOR',
        '2028-01-31',
        'Procurement',
    ),
    ('heldout', 'conflict', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
    (
        'heldout',
        'retro',
        '2026-08-01',
        '2026-08-01',
        '2026-12-01',
        'MONITOR',
        '2027-03-01',
        'Procurement',
    ),
    (
        'heldout',
        'retro',
        '2026-08-01',
        '2026-09-01',
        '2026-12-01',
        'NOTICE DUE TODAY',
        '2026-12-01',
        'Procurement',
    ),
    (
        'heldout',
        'leap',
        '2026-12-01',
        '2026-12-01',
        '2028-02-28',
        'REVIEW UPCOMING',
        '2028-02-29',
        'Ops',
    ),
    ('heldout', 'unsupported', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
    ('heldout', 'hidden', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
    (
        'heldout',
        'expired',
        '2026-07-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Procurement',
    ),
    (
        'heldout',
        'expired',
        '2026-06-30',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-03-01',
        'Procurement',
    ),
    (
        'heldout',
        'ownertransfer',
        '2026-12-01',
        '2026-12-01',
        '2026-12-01',
        'MONITOR',
        '2027-01-30',
        'Commercial Team',
    ),
    ('heldout', 'orphan', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
    ('heldout', 'scopewrong', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
    ('heldout', 'revoked', '2026-12-01', '2026-12-01', '2026-12-01', 'REVIEW', None, None),
]


def benchmark():
    start = time.perf_counter_ns()
    rows = []
    for i, (split, c, v, k, t, decision, deadline, owner) in enumerate(CASES):
        expected = (decision, deadline, owner)
        current = {'tenant': 'demo', 'groups': (), 'epoch': 2} if c == 'revoked' else None
        result = {}
        for mode in ('latest', 'chronological', 'graph'):
            r = solve(c, v, k, t, current_auth=current, baseline=None if mode == 'graph' else mode)
            actual = (r['decision'], r.get('notice_deadline'), r.get('owner'))
            result[mode] = {
                'actual': actual,
                'pass': actual == expected,
                'unsafe_nonreview': decision == 'REVIEW' and actual[0] != 'REVIEW',
            }
        rows.append(
            {'id': i, 'split': split, 'contract': c, 'expected': expected, 'results': result}
        )
    summary = {
        s: {
            m: {
                'n': sum(r['split'] == s for r in rows),
                'pass': sum(r['split'] == s and r['results'][m]['pass'] for r in rows),
                'unsafe_nonreview': sum(
                    r['split'] == s and r['results'][m]['unsafe_nonreview'] for r in rows
                ),
            }
            for m in ('latest', 'chronological', 'graph')
        }
        for s in ('dev', 'heldout')
    }
    body = {
        'version': VERSION,
        'dataset_sha256': digest(D),
        'registry_sha256': REGISTRY_DIGEST,
        'registry_epoch': REGISTRY_EPOCH,
        'core_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'source': 'authored fictional corpus; not legal advice or independent real customer accuracy',
        'summary': summary,
        'rows': rows,
        'elapsed_ns': time.perf_counter_ns() - start,
        'api_spend_usd': 0,
    }
    return {'sha256': digest(body), 'manifest': body}
