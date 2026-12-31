import unittest, json, threading, urllib.request
import core, server


class Regression(unittest.TestCase):
    def query(self, c='basic'):
        return core.solve(c, '2026-12-01', '2026-12-01', '2026-12-01')

    def assertGeneric(self, r):
        self.assertEqual(r, core.abstain(core.GENERIC_REVIEW))

    def test_exact_audit_reproducer(self):
        core.D.append(
            core.doc(
                'demo',
                'basic',
                'restricted-new',
                {'notice': '120 calendar days'},
                valid='2026-07-01',
                known='2026-07-01',
                groups=('legal',),
                supersedes='basic-base',
            )
        )
        try:
            self.assertGeneric(self.query())
            self.assertNotIn('restricted-new', json.dumps(self.query()))
        finally:
            core.D.pop()

    def test_unregistered_visible_and_cross_tenant(self):
        core.D.append(
            core.doc(
                'demo',
                'partial',
                'new-visible',
                {'notice': '120 calendar days'},
                valid='2026-07-01',
                known='2026-07-01',
                supersedes='partial-amend',
            )
        )
        try:
            self.assertGeneric(self.query('partial'))
        finally:
            core.D.pop()
        before = self.query()
        core.D.append(core.doc('other', 'basic', 'new-other', {'notice': '120 calendar days'}))
        try:
            self.assertEqual(before, self.query())
        finally:
            core.D.pop()

    def test_missing_or_modified_registry_metadata(self):
        old = core.D[0].copy()
        try:
            core.D[0]['groups'] = ['legal']
            self.assertGeneric(self.query())
        finally:
            core.D[0] = old
        d = core.D.pop(0)
        try:
            self.assertGeneric(self.query())
        finally:
            core.D.insert(0, d)

    def test_registered_hidden_and_epoch_same_generic(self):
        self.assertGeneric(self.query('hidden'))
        self.assertGeneric(
            core.solve(
                'basic',
                '2026-12-01',
                '2026-12-01',
                '2026-12-01',
                current_auth={'tenant': 'demo', 'groups': ('procurement',), 'epoch': 2},
            )
        )

    def test_delta_evidence_and_confirmers(self):
        d = core.task_delta(
            'partial', '2026-05-01', '2026-05-01', '2026-12-01', '2026-12-01', '2026-12-10'
        )
        self.assertEqual(d['prior_task']['deadline'], '2027-01-30')
        self.assertEqual(d['proposed_task']['deadline'], '2026-12-31')
        self.assertEqual([c['field'] for c in d['changes']], ['notice'])
        self.assertEqual(d['changes'][0]['new_evidence']['document'], 'partial-amend')
        d = core.task_delta(
            'ownertransfer', '2026-01-01', '2026-01-01', '2026-12-01', '2026-12-01', '2026-12-10'
        )
        self.assertEqual(d['confirmers'], ['Legal / Procurement', 'Procurement', 'Commercial Team'])
        d = core.task_delta(
            'hidden', '2026-01-01', '2026-01-01', '2026-12-01', '2026-12-01', '2026-12-10'
        )
        self.assertEqual(d['changes'], [])
        self.assertEqual(d['confirmers'], [])
        self.assertEqual(
            core.task_delta(
                'basic', '2026-01-01', '2026-01-01', '2026-12-01', '2026-12-01', '2026-12-10'
            )['decision'],
            'NO_CHANGE',
        )

    def test_api_audit_attack_and_delta(self):
        s = server.make_server(0)
        t = threading.Thread(target=s.serve_forever, daemon=True)
        t.start()
        u = 'http://127.0.0.1:' + str(s.server_port)

        def post(path, data):
            with urllib.request.urlopen(
                urllib.request.Request(
                    u + path,
                    data=json.dumps(data).encode(),
                    headers={'Content-Type': 'application/json'},
                ),
                timeout=3,
            ) as r:
                return json.load(r)

        q = {
            'contract': 'basic',
            'valid_at': '2026-12-01',
            'known_at': '2026-12-01',
            'as_of': '2026-12-01',
        }
        try:
            core.D.append(
                core.doc(
                    'demo',
                    'basic',
                    'restricted-new',
                    {'notice': '120 calendar days'},
                    valid='2026-07-01',
                    known='2026-07-01',
                    groups=('legal',),
                    supersedes='basic-base',
                )
            )
            try:
                self.assertGeneric(post('/run', q))
            finally:
                core.D.pop()
            r = post(
                '/delta',
                q
                | {
                    'contract': 'partial',
                    'old_valid_at': '2026-05-01',
                    'old_known_at': '2026-05-01',
                },
            )
            self.assertEqual(r['decision'], 'PROPOSE REVIEW ONLY')
        finally:
            s.shutdown()
            s.server_close()
            t.join()
