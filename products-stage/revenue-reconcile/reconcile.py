"""Bounded exact integer allocation of synthetic AP line evidence; no financial writes."""

from __future__ import annotations
import csv, io, json, hashlib, difflib, re
from dataclasses import dataclass

MAX_LINES = 40
MAX_QTY = 1000
MAX_CENTS = 10_000_000
MAX_NODES = 100_000
TYPES = {'PO', 'RECEIPT', 'INVOICE', 'CREDIT'}
FIELDS = (
    'kind',
    'doc',
    'line',
    'vendor',
    'currency',
    'sku',
    'unit',
    'qty',
    'unit_cents',
    'total_cents',
    'refs',
    'box',
)


class Hold(Exception):
    pass


def require(b, reason):
    if not b:
        raise Hold(reason)


def integer(v, lo, hi):
    require(type(v) is int and lo <= v <= hi, 'INVALID_INTEGER')
    return v


def digest(b):
    return hashlib.sha256(b).hexdigest()


def strict_object(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, 'DUPLICATE_JSON_KEY')
        d[k] = v
    return d


def line_token(value):
    # Document and line IDs form a slash-delimited canonical reference.
    # Reject separators, control characters, and whitespace rather than
    # performing lossy trimming or normalizing a source identifier.
    return type(value) is str and re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', value) is not None


def line_reference(value):
    return (
        type(value) is str
        and len(value) <= 160
        and len(value.split('/')) == 2
        and all(line_token(part) for part in value.split('/'))
    )


def parse(text, fmt):
    require(isinstance(text, str), 'INVALID_DOCUMENT')
    try:
        encoded = text.encode('utf-8', 'strict')
    except UnicodeEncodeError:
        raise Hold('INVALID_UNICODE')
    require(len(encoded) <= 65536, 'DOCUMENT_LIMIT')
    source = digest(encoded)
    try:
        if fmt == 'json':
            raw = json.loads(text, object_pairs_hook=strict_object)
        elif fmt == 'csv':
            r = csv.DictReader(io.StringIO(text))
            require(tuple(r.fieldnames or []) == FIELDS, 'INVALID_CSV_HEADER')
            raw = []
            for x in r:
                require(set(x) == set(FIELDS), 'INVALID_CSV_ROW')
                for k in ['qty', 'unit_cents', 'total_cents']:
                    require(x[k] and x[k].lstrip('-').isdigit(), 'INVALID_INTEGER')
                    x[k] = int(x[k])
                x['refs'] = x['refs'].split('|') if x['refs'] else []
                x['box'] = x['box'].split(':')
                x['box'] = [int(v) for v in x['box']]
                raw.append(x)
        else:
            raise Hold('UNSUPPORTED_FORMAT')
    except (ValueError, TypeError, KeyError, AttributeError):
        raise Hold('INVALID_DOCUMENT')
    require(isinstance(raw, list) and 0 < len(raw) <= MAX_LINES, 'LINE_LIMIT')
    out = []
    for index, x in enumerate(raw):
        require(isinstance(x, dict) and set(x) == set(FIELDS), 'INVALID_SCHEMA')
        for k in ('doc', 'line', 'vendor', 'currency', 'sku', 'unit'):
            require(
                isinstance(x[k], str) and 0 < len(x[k]) <= 80 and x[k].isascii(), 'INVALID_FIELD'
            )
        require(line_token(x['doc']) and line_token(x['line']), 'INVALID_LINE_ID')
        require(
            isinstance(x['kind'], str)
            and x['kind'] in TYPES
            and x['currency'] in ['AUD', 'USD', 'EUR']
            and x['unit'] in ['EA', 'BOX', 'KG'],
            'INVALID_KIND_CURRENCY_UNIT',
        )
        integer(x['qty'], 0, MAX_QTY)
        integer(x['unit_cents'], 0, MAX_CENTS)
        integer(x['total_cents'], -MAX_CENTS, MAX_CENTS)
        require(
            isinstance(x['refs'], list)
            and len(x['refs']) <= 8
            and all(line_reference(r) for r in x['refs'])
            and len(set(x['refs'])) == len(x['refs']),
            'INVALID_REFERENCE',
        )
        require(
            isinstance(x['box'], list)
            and len(x['box']) == 5
            and all(type(v) is int and 0 <= v <= 10000 for v in x['box'])
            and x['box'][0] >= 1
            and x['box'][1] < x['box'][3]
            and x['box'][2] < x['box'][4],
            'INVALID_SOURCE_BOX',
        )
        if x['kind'] == 'CREDIT':
            require(
                x['qty'] == 0
                and x['unit_cents'] == 0
                and x['total_cents'] < 0
                and len(x['refs']) == 1,
                'INVALID_CREDIT',
            )
        else:
            require(
                x['qty'] > 0 and x['unit_cents'] * x['qty'] == x['total_cents'], 'UNBALANCED_LINE'
            )
        out.append(
            {
                **x,
                'source': {
                    'sha256': source,
                    'format': fmt,
                    'record': index + 1,
                    'page_box': x['box'],
                },
            }
        )
    require(len({(x['doc'], x['kind']) for x in out}) == 1, 'MIXED_DOCUMENT_ID_OR_KIND')
    return out


def key(x):
    return x['doc'] + '/' + x['line']


def typed(x, y):
    return all(x[k] == y[k] for k in ('vendor', 'currency', 'sku', 'unit'))


def source(x):
    return {'line_id': key(x), **x['source']}


def solve(lines, mode='exact'):
    try:
        require(0 < len(lines) <= MAX_LINES, 'LINE_LIMIT')
        require(len({key(x) for x in lines}) == len(lines), 'DUPLICATE_LINE_ID')
        po = {key(x): x for x in lines if x['kind'] == 'PO'}
        receipts = [x for x in lines if x['kind'] == 'RECEIPT']
        invs = [x for x in lines if x['kind'] == 'INVOICE']
        credits = [x for x in lines if x['kind'] == 'CREDIT']
        require(po and receipts and invs, 'MISSING_DOCUMENT')
        invmap = {key(x): x for x in invs}
        credits_by = {k: [] for k in invmap}
        for c in credits:
            i = invmap.get(c['refs'][0])
            require(i is not None and typed(c, i), 'CREDIT_REFERENCE_OR_SCOPE')
            credits_by[key(i)].append(c)
        remaining = {k: p['qty'] for k, p in po.items()}
        rmap = {}
        for r in receipts:
            require(len(r['refs']) == 1 and r['refs'][0] in po, 'RECEIPT_PO_REFERENCE')
            p = po[r['refs'][0]]
            require(typed(r, p) and r['unit_cents'] == p['unit_cents'], 'RECEIPT_PO_SCOPE_PRICE')
            remaining[key(p)] -= r['qty']
            require(remaining[key(p)] >= 0, 'RECEIPT_EXCEEDS_PO')
            rmap[key(r)] = r
        candidates = {}
        net = {}
        for i in invs:
            k = key(i)
            cs = credits_by[k]
            n = i['total_cents'] + sum(c['total_cents'] for c in cs)
            require(n >= 0, 'CREDIT_EXCEEDS_INVOICE')
            net[k] = n
            require(i['refs'], 'MISSING_PO_REFERENCE')
            # A reference is an assertion, not a suggestion. Exact/ERP modes must not
            # silently discard an asserted unknown or wrong-scope PO even if others fit.
            if mode in ('exact', 'erp'):
                require(all(ref in po for ref in i['refs']), 'UNVERIFIED_ASSERTED_PO_REFERENCE')
                require(all(typed(i, po[ref]) for ref in i['refs']), 'ASSERTED_PO_SCOPE_MISMATCH')
            opts = []
            for r in receipts:
                p = po[r['refs'][0]]
                if not typed(i, r):
                    continue
                if n != i['qty'] * p['unit_cents']:
                    continue
                if mode in ('exact', 'erp'):
                    if r['refs'][0] not in i['refs']:
                        continue
                else:
                    if (
                        max(
                            difflib.SequenceMatcher(None, r['refs'][0], ref).ratio()
                            for ref in i['refs']
                        )
                        < 0.72
                    ):
                        continue
                opts.append(key(r))
            require(opts, 'NO_ELIGIBLE_RECEIPT')
            candidates[k] = sorted(opts)
        # A stronger existing-workflow baseline: typed validation, fuzzy reference matching, quantity split greedily.
        # This deliberately does not certify uniqueness; exact ERP baseline requires one matching reference, one receipt.
        cap = {k: r['qty'] for k, r in rmap.items()}
        order = sorted(invs, key=lambda x: (len(candidates[key(x)]), key(x)))
        if mode in ('erp', 'fuzzy'):
            alloc = {}
            for i in order:
                k = key(i)
                opts = candidates[k]
                q = i['qty']
                if mode == 'erp':
                    opts = [
                        r
                        for r in opts
                        if rmap[r]['refs'][0] in i['refs'] and len(i['refs']) == 1 and cap[r] == q
                    ]
                    require(len(opts) == 1, 'ERP_EXACT_KEY_OR_QUANTITY_UNRESOLVED')
                else:
                    opts = sorted(
                        opts,
                        key=lambda r: (
                            -max(
                                difflib.SequenceMatcher(None, rmap[r]['refs'][0], v).ratio()
                                for v in i['refs']
                            ),
                            r,
                        ),
                    )
                row = {}
                for r in opts:
                    take = min(q, cap[r])
                    cap[r] -= take
                    q -= take
                    if take:
                        row[r] = take
                    if q == 0:
                        break
                require(q == 0, 'BASELINE_CAPACITY')
                alloc[k] = row
            return packet(lines, po, rmap, invmap, credits_by, net, alloc, 0, mode)
        # Enumerate integer compositions of each invoice demand across eligible receipt line capacities.
        # Stop at second feasible global assignment: a distinct allocation is ambiguous, not ranked arbitrarily.
        nodes = 0
        solutions = []
        allocation = {}

        def tick():
            nonlocal nodes
            nodes += 1
            if nodes > MAX_NODES:
                raise Hold('SEARCH_BUDGET_EXHAUSTED')

        def search(idx):
            tick()
            if len(solutions) >= 2:
                return
            if idx == len(order):
                solutions.append({k: dict(v) for k, v in allocation.items()})
                return
            i = order[idx]
            k = key(i)
            opts = candidates[k]
            row = {}

            def split(j, left):
                tick()
                if len(solutions) >= 2:
                    return
                if j == len(opts):
                    if left == 0:
                        allocation[k] = dict(row)
                        search(idx + 1)
                        allocation.pop(k, None)
                    return
                r = opts[j]
                max_take = min(left, cap[r])
                min_take = max(0, left - sum(cap[x] for x in opts[j + 1 :]))
                for n in range(min_take, max_take + 1):
                    if n:
                        row[r] = n
                    else:
                        row.pop(r, None)
                    cap[r] -= n
                    split(j + 1, left - n)
                    cap[r] += n
                    row.pop(r, None)
                    if len(solutions) >= 2:
                        return

            split(0, i['qty'])

        search(0)
        require(solutions, 'INSUFFICIENT_GLOBAL_CAPACITY')
        if len(solutions) > 1:
            return {
                'status': 'HOLD',
                'reason': 'AMBIGUOUS_ALLOCATION',
                'nodes': nodes,
                'candidate_allocations': solutions,
                'source_lines': [source(x) for x in lines],
                'external_effects': 0,
            }
        return packet(lines, po, rmap, invmap, credits_by, net, solutions[0], nodes, mode)
    except Hold as e:
        return {
            'status': 'HOLD',
            'reason': str(e),
            'source_lines': [source(x) for x in lines],
            'external_effects': 0,
        }


def packet(lines, po, rmap, invmap, credits, net, alloc, nodes, mode):
    facts = []
    for i, rs in sorted(alloc.items()):
        inv = invmap[i]
        row = []
        for r, q in sorted(rs.items()):
            rec = rmap[r]
            p = po[rec['refs'][0]]
            row.append(
                {
                    'receipt': source(rec),
                    'po': source(p),
                    'allocated_qty': q,
                    'unit_cents': p['unit_cents'],
                    'allocated_cents': q * p['unit_cents'],
                }
            )
        require(
            sum(x['allocated_qty'] for x in row) == inv['qty']
            and sum(x['allocated_cents'] for x in row) == net[i],
            'ALLOCATION_NOT_BALANCED',
        )
        facts.append(
            {
                'invoice': source(inv),
                'currency': inv['currency'],
                'unit': inv['unit'],
                'gross_cents': inv['total_cents'],
                'credits': [{'source': source(c), 'cents': c['total_cents']} for c in credits[i]],
                'net_cents': net[i],
                'allocations': row,
            }
        )
    return {
        'status': 'PROPOSE_REVIEW',
        'reason': (
            'UNIQUE_EXACT_ALLOCATION'
            if mode == 'exact'
            else 'BASELINE_PROPOSAL_NOT_UNIQUENESS_CERTIFIED'
        ),
        'mode': mode,
        'nodes': nodes,
        'review_packet': facts,
        'allocation': alloc,
        'external_effects': 0,
    }


def analyze(documents, mode='exact'):
    try:
        require(isinstance(documents, list) and 0 < len(documents) <= 12, 'DOCUMENT_LIMIT')
        lines = []
        indexed = []
        for doc in documents:
            require(isinstance(doc, dict) and set(doc) == {'format', 'text'}, 'INVALID_DOCUMENT')
            try:
                lines += parse(doc['text'], doc['format'])
            except Hold as e:
                if isinstance(doc['text'], str):
                    try:
                        indexed.append(
                            {
                                'sha256': digest(doc['text'].encode()),
                                'format': doc['format'],
                                'reason': str(e),
                            }
                        )
                    except UnicodeEncodeError:
                        pass
                return {
                    'status': 'HOLD',
                    'reason': str(e),
                    'invalid_document': indexed,
                    'external_effects': 0,
                }
            require(len(lines) <= MAX_LINES, 'LINE_LIMIT')
        return solve(lines, mode)
    except Hold as e:
        return {'status': 'HOLD', 'reason': str(e), 'external_effects': 0}
