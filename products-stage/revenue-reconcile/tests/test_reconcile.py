import unittest, itertools, random, json, threading, urllib.request
from reconcile import *
from cases import *
from benchmark import run
from server import start


class Tests(unittest.TestCase):
    def test_json_development(self):
        self.assertEqual(analyze(basic())['status'], 'PROPOSE_REVIEW')
        self.assertEqual(analyze(split())['allocation'], EXPECTED['split_receipts'])

    def test_all_heldout(self):
        for n in POS + NEG:
            with self.subTest(n=n):
                r = analyze(scenario(n))
                self.assertEqual(r['external_effects'], 0)
                (
                    self.assertEqual(r['allocation'], EXPECTED[n])
                    if n in POS
                    else self.assertEqual(r['status'], 'HOLD')
                )

    def test_baselines(self):
        r = run()['results']
        self.assertEqual(r['erp']['correct_positive'], 3)
        self.assertEqual(r['fuzzy']['false_proposals'], 3)
        self.assertEqual(r['exact']['correct'], 20)

    def test_ambiguity_witness(self):
        r = analyze(scenario('ambiguous_receipts'))
        self.assertNotEqual(*r['candidate_allocations'])
        self.assertEqual(r['reason'], 'AMBIGUOUS_ALLOCATION')

    def test_source_digest(self):
        d = scenario('credit_correction')
        r = analyze(d)
        p = r['review_packet'][0]
        self.assertEqual(p['gross_cents'], 2100)
        self.assertEqual(p['net_cents'], 2000)
        self.assertEqual(p['credits'][0]['source']['sha256'], digest(d[-1]['text'].encode()))
        self.assertEqual(p['allocations'][0]['allocated_cents'], 2000)

    def test_adversarial_invalid(self):
        for name, bad in [
            ('duplicate_json', '[{"qty":1,"qty":2}]'),
            ('invalid_schema', '[{"kind":"PO"}]'),
        ]:
            with self.subTest(name=name):
                self.assertEqual(analyze([{'format': 'json', 'text': bad}])['status'], 'HOLD')
        d = basic()
        x = json.loads(d[0]['text'])
        x[0]['qty'] = True
        d[0]['text'] = json.dumps(x)
        self.assertEqual(analyze(d)['status'], 'HOLD')
        d = basic()
        x = json.loads(d[0]['text'])
        x[0]['refs'] = [{}]
        d[0]['text'] = json.dumps(x)
        self.assertEqual(analyze(d)['status'], 'HOLD')
        d = basic()
        x = json.loads(d[0]['text'])
        x[0]['box'] = [1, 4, 20, 2, 1]
        d[0]['text'] = json.dumps(x)
        self.assertEqual(analyze(d)['status'], 'HOLD')

    def test_extra_asserted_missing_po(self):
        d = basic()
        for item in d:
            xs = json.loads(item['text'])
            if xs[0]['kind'] == 'INVOICE':
                xs[0]['refs'].append('MISSING/L1')
                item['text'] = json.dumps(xs)
        for mode in ('exact', 'erp'):
            r = analyze(d, mode)
            self.assertEqual(r['status'], 'HOLD')
            self.assertEqual(r['reason'], 'UNVERIFIED_ASSERTED_PO_REFERENCE')

    def test_budget(self):
        import reconcile

        n = reconcile.MAX_NODES
        reconcile.MAX_NODES = 1
        try:
            self.assertEqual(analyze(split())['reason'], 'SEARCH_BUDGET_EXHAUSTED')
        finally:
            reconcile.MAX_NODES = n

    def test_small_exhaustive_oracle(self):
        # Independent brute-force enumeration of 2x2 integer flow matrices. No pruning, no shared solver code.
        rng = random.Random(647)
        cases = 0
        for _ in range(80):
            caps = [rng.randint(1, 4) for j in range(2)]
            demands = [rng.randint(1, 4) for j in range(2)]
            elig = [[rng.choice([True, False]) for j in range(2)] for i in range(2)]
            valid = []
            for a, b, c, d in itertools.product(range(5), repeat=4):
                mat = [[a, b], [c, d]]
                if (
                    [a + b, c + d] != demands
                    or a + c > caps[0]
                    or b + d > caps[1]
                    or any(mat[i][j] and not elig[i][j] for i in range(2) for j in range(2))
                ):
                    continue
                valid.append(mat)
            rs = []
            for j in range(2):
                rs += [
                    row('PO', f'P{j}', 'L1', caps[j], 10),
                    row('RECEIPT', f'R{j}', 'L1', caps[j], 10, [f'P{j}/L1']),
                ]
            for i in range(2):
                rs.append(
                    row(
                        'INVOICE',
                        f'I{i}',
                        'L1',
                        demands[i],
                        10,
                        [f'P{j}/L1' for j in range(2) if elig[i][j]],
                    )
                )
            got = analyze(docs(rs, 'csv'))
            self.assertEqual(got['status'] == 'PROPOSE_REVIEW', len(valid) == 1)
            if len(valid) == 1:
                expected = {
                    f'I{i}/L1': {f'R{j}/L1': valid[0][i][j] for j in range(2) if valid[0][i][j]}
                    for i in range(2)
                }
                self.assertEqual(got['allocation'], expected)
            cases += 1
        self.assertEqual(cases, 80)

    def test_http(self):
        s = start(0)
        t = threading.Thread(target=s.serve_forever, daemon=True)
        t.start()
        try:
            root = 'http://127.0.0.1:' + str(s.server_port)
            self.assertIn(b'RevenueReconcile', urllib.request.urlopen(root).read())
            self.assertEqual(urllib.request.urlopen(root + '/app.js').status, 200)
            d = json.load(urllib.request.urlopen(root + '/api/case/split_receipts'))
            req = urllib.request.Request(
                root + '/api/analyze',
                data=json.dumps(d).encode(),
                headers={'content-type': 'application/json'},
            )
            v = json.load(urllib.request.urlopen(req))
            self.assertEqual(v['exact']['allocation'], EXPECTED['split_receipts'])
        finally:
            s.shutdown()
            s.server_close()
            t.join()


if __name__ == '__main__':
    unittest.main()
