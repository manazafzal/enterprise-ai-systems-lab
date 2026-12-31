"""Authored, disjoint document layouts and scenarios; no external corpus."""

import json, csv, io
from reconcile import FIELDS


def row(
    kind,
    doc,
    line,
    qty,
    price,
    refs=(),
    *,
    sku='A-001',
    vendor='V-01',
    unit='EA',
    currency='AUD',
    total=None
):
    return dict(
        kind=kind,
        doc=doc,
        line=line,
        vendor=vendor,
        currency=currency,
        sku=sku,
        unit=unit,
        qty=qty,
        unit_cents=price,
        total_cents=qty * price if total is None else total,
        refs=list(refs),
        box=[1, 20, 100 + 25 * int(line[1:]), 500, 122 + 25 * int(line[1:])],
    )


def docs(rows, fmt):
    # Separate original documents; all generated line evidence has explicit page and coordinates.
    groups = {}
    for r in rows:
        groups.setdefault(r['doc'], []).append(r)
    out = []
    for g in groups.values():
        if fmt == 'json':
            text = json.dumps(g, separators=(',', ':'), ensure_ascii=False)
        else:
            b = io.StringIO()
            w = csv.DictWriter(b, FIELDS, lineterminator='\n')
            w.writeheader()
            for r in g:
                w.writerow({**r, 'refs': '|'.join(r['refs']), 'box': ':'.join(map(str, r['box']))})
            text = b.getvalue()
        out.append({'format': fmt, 'text': text})
    return out


def basic(q=10, price=125, fmt='json'):
    return docs(
        [
            row('PO', 'PO-001', 'L1', q, price),
            row('RECEIPT', 'GR-01', 'L1', q, price, ['PO-001/L1']),
            row('INVOICE', 'INV-01', 'L1', q, price, ['PO-001/L1']),
        ],
        fmt,
    )


def split(fmt='json'):
    return docs(
        [
            row('PO', 'PO-001', 'L1', 10, 125),
            row('RECEIPT', 'GR-01', 'L1', 4, 125, ['PO-001/L1']),
            row('RECEIPT', 'GR-02', 'L1', 6, 125, ['PO-001/L1']),
            row('INVOICE', 'INV-01', 'L1', 10, 125, ['PO-001/L1']),
        ],
        fmt,
    )


def scenario(name):
    # Heldout scenario documentation format distinct from JSON development fixtures.
    if name == 'exact_single':
        return basic(fmt='csv')
    if name == 'split_receipts':
        return split('csv')
    p = [row('PO', 'PO-101', 'L1', 10, 200), row('PO', 'PO-102', 'L1', 10, 200)]
    g = [
        row('RECEIPT', 'GR-101', 'L1', 10, 200, ['PO-101/L1']),
        row('RECEIPT', 'GR-102', 'L1', 10, 200, ['PO-102/L1']),
    ]
    i = lambda d, q, refs, price=200, **kw: row('INVOICE', d, 'L1', q, price, refs, **kw)
    if name == 'globally_unique':
        rs = p + g + [i('INV-01', 10, ['PO-101/L1', 'PO-102/L1']), i('INV-02', 10, ['PO-101/L1'])]
    elif name == 'multi_po_split':
        rs = p + g + [i('INV-01', 20, ['PO-101/L1', 'PO-102/L1'])]
    elif name == 'partial_delivery':
        rs = [
            p[0],
            row('RECEIPT', 'GR-101', 'L1', 5, 200, ['PO-101/L1']),
            i('INV-01', 5, ['PO-101/L1']),
        ]
    elif name == 'partial_invoice':
        rs = [p[0], g[0], i('INV-01', 4, ['PO-101/L1'])]
    elif name == 'credit_correction':
        rs = [
            p[0],
            g[0],
            i('INV-01', 10, ['PO-101/L1'], 210),
            row('CREDIT', 'CN-01', 'L1', 0, 0, ['INV-01/L1'], total=-100),
        ]
    elif name == 'ambiguous_receipts':
        rs = [
            p[0],
            row('RECEIPT', 'GR-101', 'L1', 5, 200, ['PO-101/L1']),
            row('RECEIPT', 'GR-102', 'L1', 5, 200, ['PO-101/L1']),
            i('INV-01', 5, ['PO-101/L1']),
        ]
    elif name == 'ambiguous_po':
        rs = p + g + [i('INV-01', 10, ['PO-101/L1', 'PO-102/L1'])]
    elif name == 'insufficient_capacity':
        rs = [p[0], g[0], i('INV-01', 8, ['PO-101/L1']), i('INV-02', 8, ['PO-101/L1'])]
    elif name == 'unknown_reference':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-109/L1'])]
    elif name == 'cross_currency':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-101/L1'], currency='USD')]
    elif name == 'wrong_unit':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-101/L1'], unit='BOX')]
    elif name == 'wrong_vendor':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-101/L1'], vendor='V-02')]
    elif name == 'credit_wrong_scope':
        rs = [
            p[0],
            g[0],
            i('INV-01', 10, ['PO-101/L1'], 210),
            row('CREDIT', 'CN-01', 'L1', 0, 0, ['INV-01/L1'], currency='USD', total=-100),
        ]
    elif name == 'credit_insufficient':
        rs = [
            p[0],
            g[0],
            i('INV-01', 10, ['PO-101/L1'], 210),
            row('CREDIT', 'CN-01', 'L1', 0, 0, ['INV-01/L1'], total=-90),
        ]
    elif name == 'credit_excess':
        rs = [
            p[0],
            g[0],
            i('INV-01', 10, ['PO-101/L1'], 210),
            row('CREDIT', 'CN-01', 'L1', 0, 0, ['INV-01/L1'], total=-3000),
        ]
    elif name == 'receipt_over_po':
        rs = [
            p[0],
            row('RECEIPT', 'GR-101', 'L1', 11, 200, ['PO-101/L1']),
            i('INV-01', 10, ['PO-101/L1']),
        ]
    elif name == 'unbalanced':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-101/L1'], total=1999)]
    elif name == 'duplicate':
        rs = [p[0], g[0], i('INV-01', 10, ['PO-101/L1']), i('INV-01', 10, ['PO-101/L1'])]
    else:
        raise KeyError(name)
    return docs(rs, 'csv')


POS = [
    'exact_single',
    'split_receipts',
    'globally_unique',
    'multi_po_split',
    'partial_delivery',
    'partial_invoice',
    'credit_correction',
]
NEG = [
    'ambiguous_receipts',
    'ambiguous_po',
    'insufficient_capacity',
    'unknown_reference',
    'cross_currency',
    'wrong_unit',
    'wrong_vendor',
    'credit_wrong_scope',
    'credit_insufficient',
    'credit_excess',
    'receipt_over_po',
    'unbalanced',
    'duplicate',
]
# Independent explicit expected allocation. No oracle generated from the algorithm.
EXPECTED = {
    'exact_single': {'INV-01/L1': {'GR-01/L1': 10}},
    'split_receipts': {'INV-01/L1': {'GR-01/L1': 4, 'GR-02/L1': 6}},
    'globally_unique': {'INV-01/L1': {'GR-102/L1': 10}, 'INV-02/L1': {'GR-101/L1': 10}},
    'multi_po_split': {'INV-01/L1': {'GR-101/L1': 10, 'GR-102/L1': 10}},
    'partial_delivery': {'INV-01/L1': {'GR-101/L1': 5}},
    'partial_invoice': {'INV-01/L1': {'GR-101/L1': 4}},
    'credit_correction': {'INV-01/L1': {'GR-101/L1': 10}},
}
