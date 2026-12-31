import unittest, json
from pathlib import Path
from engine import *


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.w = Warehouse(n=5000, seed=77)

    def tearDown(self):
        self.w.close()

    def test_preview_does_not_mutate(self):
        before = self.w.snapshot(0)
        c, sv = scenario('batch', self.w)
        m = self.w.plan(c, sv, 'static')
        self.assertEqual(self.w.version, 0)
        self.assertEqual(before, self.w.snapshot(0))
        self.assertEqual(m['rollback']['source_sha256'], before['source_sha256'])
        self.assertGreater(m['scope']['affected_features'], 0)

    def test_digest_bound_to_intent_parent_strategy(self):
        c, sv = scenario('late', self.w)
        m = self.w.plan(c, sv, 'incremental')
        changed = [{**c[0], 'amount_cents': c[0]['amount_cents'] + 1}]
        with self.assertRaisesRegex(ValueError, 'manifest mismatch'):
            self.w.apply(changed, sv, strategy='incremental', approved_hash=m['plan_sha256'])
        with self.assertRaisesRegex(ValueError, 'manifest mismatch'):
            self.w.apply(c, sv, strategy='full', approved_hash=m['plan_sha256'])
        self.assertEqual(self.w.version, 0)
        r = self.w.apply(c, sv, strategy='incremental', approved_hash=m['plan_sha256'])
        self.assertTrue(r['equal'])
        self.assertEqual(r['approval']['approval_kind'], 'LOCAL_REVIEW_ACK')
        self.assertEqual(
            self.w.db.execute('SELECT plan_sha FROM approval_manifest').fetchone()[0],
            m['plan_sha256'],
        )

    def test_full_prefix_oracle_moves_delete_schema_boundary(self):
        old = self.w.snapshot(0)
        for name in SCENARIOS:
            c, sv = scenario(name, self.w)
            m = self.w.plan(c, sv, 'full')
            r = self.w.apply(c, sv, strategy='full', approved_hash=m['plan_sha256'])
            self.assertTrue(r['equal'])
        self.assertEqual(self.w.snapshot(0), old)

    def test_full_and_incremental_same_digest(self):
        w2 = Warehouse(n=5000, seed=77)
        try:
            for name in SCENARIOS:
                x, s = scenario(name, self.w)
                y, t = scenario(name, w2)
                a = self.w.apply(x, s, strategy='incremental')
                b = w2.apply(y, t, strategy='full')
                self.assertEqual(a['feature_sha256'], b['feature_sha256'])
                self.assertEqual(a['source_sha256'], b['source_sha256'])
        finally:
            w2.close()

    def test_parent_hash_makes_stale_plan_invalid(self):
        x, s = scenario('late', self.w)
        m = self.w.plan(x, s, 'incremental')
        self.w.apply([], strategy='incremental')
        with self.assertRaisesRegex(ValueError, 'manifest mismatch'):
            self.w.apply(x, s, strategy='incremental', approved_hash=m['plan_sha256'])

    def test_full_oracle_mismatch_rollback(self):
        baseline = self.w.snapshot(0)
        ref = self.w.oracle
        self.w.oracle = lambda v: []
        c, s = scenario('late', self.w)
        with self.assertRaises(AssertionError):
            self.w.apply(c, s, strategy='full')
        self.w.oracle = ref
        self.assertEqual(self.w.version, 0)
        self.assertEqual(self.w.snapshot(0), baseline)
        self.assertEqual(
            self.w.db.execute('SELECT count(*) FROM approval_manifest').fetchone()[0], 0
        )

    def test_static_exact_scope_not_batch_count(self):
        # 120 events concentrated means no unnecessary broad/full trigger.
        ids = [
            r[0]
            for r in self.w.db.execute(
                "SELECT event_id FROM event_revision WHERE account<4 LIMIT 120"
            )
        ]
        c = [dict(op='update', id=i, account=0, day=0, amount_cents=100) for i in ids]
        m = self.w.plan(c, strategy='static')
        self.assertLess(m['scope']['affected_features'], 3000)
        self.assertEqual(m['chosen'], 'incremental')


if __name__ == '__main__':
    unittest.main(verbosity=2)
