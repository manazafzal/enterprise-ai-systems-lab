import unittest, threading, json, urllib.request, urllib.error
import core, server
from hashlib import sha256


class TestContract(unittest.TestCase):
    def test_benchmark(self):
        b = core.benchmark()['manifest']
        self.assertEqual(b['summary']['heldout']['graph']['pass'], 12)
        self.assertEqual(b['summary']['heldout']['chronological']['unsafe_nonreview'], 3)
        self.assertFalse(
            {r[1] for r in core.CASES if r[0] == 'dev'}
            & {r[1] for r in core.CASES if r[0] == 'heldout'}
        )

    def test_source_and_rank(self):
        r = core.solve('partial', '2026-12-01', '2026-12-01', '2026-12-10')
        self.assertEqual(r['notice_deadline'], '2026-12-31')
        for c in r['citations']:
            self.assertEqual(c['source_text'][c['start'] : c['end']], c['excerpt'])
            self.assertEqual(sha256(c['source_text'].encode()).hexdigest(), c['source_sha256'])
        self.assertEqual({x['id'] for x in r['retrieval']}, {'partial-base', 'partial-amend'})
        self.assertEqual(len([e for e in r['graph'] if e['type'] == 'supports']), 3)

    def test_acls_revocation_and_conflict(self):
        for c in ('hidden', 'conflict', 'orphan', 'scopewrong', 'unsupported'):
            r = core.solve(c, '2026-12-01', '2026-12-01', '2026-12-01')
            self.assertEqual(r['decision'], 'REVIEW')
            self.assertEqual(r['citations'], [])
        r = core.solve(
            'basic',
            '2026-12-01',
            '2026-12-01',
            '2026-12-01',
            auth={'tenant': 'other', 'groups': ['procurement'], 'epoch': 1},
        )
        self.assertEqual(r['citations'], [])
        r = core.solve('basic', '2026-12-01', '2026-12-01', '2026-12-01')
        self.assertNotIn('Secret Other Tenant', json.dumps(r))
        r = core.solve(
            'revoked',
            '2026-12-01',
            '2026-12-01',
            '2026-12-01',
            current_auth={'tenant': 'demo', 'groups': (), 'epoch': 2},
        )
        self.assertEqual(r['citations'], [])

    def test_date_boundary(self):
        self.assertEqual(
            core.solve('leap', '2026-12-01', '2026-12-01', '2028-02-29')['days_to_notice'], 0
        )
        for bad in ['2027-02-29', '2026-1-01', '2026-13-01']:
            with self.assertRaises(ValueError):
                core.dt(bad)

    def test_tamper_and_duplicate(self):
        d = core.doc('demo', 'x', 'x1', {'notice': '30 calendar days'})
        d['text'] += 'tampered'
        with self.assertRaises(ValueError):
            core.extract(d)
        d = core.doc('demo', 'x', 'x1', {'notice': '30 calendar days'})
        d['text'] += 'notice: 60 calendar days\n'
        d['sha256'] = sha256(d['text'].encode()).hexdigest()
        with self.assertRaises(ValueError):
            core.extract(d)

    def test_api(self):
        s = server.make_server(0)
        t = threading.Thread(target=s.serve_forever, daemon=True)
        t.start()
        base = 'http://127.0.0.1:' + str(s.server_port)

        def call(body, path='/run', headers=None):
            try:
                with urllib.request.urlopen(
                    urllib.request.Request(
                        base + path,
                        data=body,
                        headers=headers or {'Content-Type': 'application/json'},
                    ),
                    timeout=5,
                ) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, None

        try:
            good = {
                'contract': 'partial',
                'valid_at': '2026-12-01',
                'known_at': '2026-12-01',
                'as_of': '2026-12-10',
            }
            status, r = call(json.dumps(good).encode())
            self.assertEqual(status, 200)
            self.assertEqual(r['notice_deadline'], '2026-12-31')
            self.assertEqual(call(json.dumps(good | {'tenant': 'other'}).encode())[0], 400)
            self.assertEqual(
                call(json.dumps(good | {'contract': 'private-other'}).encode())[0], 400
            )
            self.assertEqual(
                call(
                    json.dumps(good).encode(),
                    headers={'Content-Type': 'application/json', 'Origin': 'https://bad.invalid'},
                )[0],
                403,
            )
            status, p = call(
                json.dumps({k: v for k, v in good.items() if k != 'contract'}).encode(),
                '/portfolio',
            )
            self.assertEqual(status, 200)
            self.assertEqual(len(p['items']), 14)
            with urllib.request.urlopen(base + '/benchmark') as r:
                self.assertEqual(
                    json.load(r)['manifest']['summary']['heldout']['graph']['pass'], 12
                )
        finally:
            s.shutdown()
            s.server_close()
            t.join()


if __name__ == '__main__':
    unittest.main()
