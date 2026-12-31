"""Generate only public, prevalidated fictional inputs and a separate test oracle."""
from pathlib import Path
import sys, json, copy

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / 'products-stage'
if __name__ == '__main__' and len(sys.argv) > 1:
    SRC = Path(sys.argv[1]).resolve()
for item in ['contractops', 'revenue-reconcile', 'dispute-trace']:
    sys.path.insert(0, str(SRC / item))

import core
import reconcile
import fixtures
import engine

def export():
    contracts, revenue, traces = {}, {}, {}
    oracle = {'contracts': [], 'revenue': [], 'traces': []}
    dates = ['2025-12-30', '2026-03-03', '2026-06-01', '2026-06-02', '2026-06-04',
             '2026-08-31', '2026-09-01', '2027-01-01']
    for key in core.CONTRACTS:
        inventory = [r for r in core.D if r['tenant'] == 'demo' and r['contract'] == key]
        if not all('procurement' in doc['groups'] for doc in inventory):
            continue
        assert tuple(sorted((r['id'],core.digest(r)) for r in inventory)) == core.REGISTRY['demo', key]
        contracts[key] = inventory
        for i, valid in enumerate(dates):
            for known in dates:
                now = ['2026-12-31', '2027-01-30', '2027-03-01'][i % 3]
                out = core.solve(key, valid, known, now)
                oracle['contracts'].append([key,valid,known,now,out['decision'],out.get('notice_deadline'),out.get('owner')])
    for row in fixtures.rows():
        if row['split'] == 'development':
            continue
        traces[row['id']] = row['case']
        for hours in [1, 12, 24, 48, 72, 168]:
            c = copy.deepcopy(row['case'])
            c['policy']['resolution_window_hours'] = hours
            verdict = engine.analyze(c)
            oracle['traces'].append([row['id'], hours, verdict['state'], verdict['review']])
    for path in sorted((SRC / 'revenue-reconcile/fixtures/heldout').glob('*.json')):
        docs = json.loads(path.read_text())['documents']
        result = reconcile.analyze(docs)
        try:
            lines = [line for d in docs for line in reconcile.parse(d['text'],d['format'])]
        except reconcile.Hold as error:
            assert path.stem == 'unbalanced' and str(error) == 'UNBALANCED_LINE'
            continue
        revenue[path.stem] = lines
        oracle['revenue'].append([path.stem, result['status'], result['reason'], result.get('allocation')])
    assert len(contracts) == 13 and len(revenue) == 19 and len(traces) == 21
    body = {'contractops': contracts, 'revenue-reconcile': revenue, 'dispute-trace': traces}
    return body,oracle

if __name__ == '__main__':
    data, checks = export()
    payload = json.dumps(data, sort_keys=True, separators=(',', ':'))
    (HERE / 'inputs.mjs').write_text('export default ' + payload + ';\n')
    (HERE / 'oracle.json').write_text(json.dumps(checks, sort_keys=True, separators=(',', ':')) + '\n')
    print({k: len(v) for k, v in checks.items()})
