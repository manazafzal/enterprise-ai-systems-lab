import unittest, random, tempfile, pathlib
from engine import *


class DataChronosTests(unittest.TestCase):
    def setUp(self):
        self.w = Warehouse(n=3500, seed=23)

    def tearDown(self):
        self.w.close()

    def assert_eq(self, r):
        self.assertTrue(r['equal'])
        self.assertEqual(r['feature_sha256'], r['oracle_sha256'])

    def test_late_event_first_day_exact_30(self):
        w = self.w
        before = w.snapshot(0)
        r = w.apply([dict(op='insert', id=8000, account=0, day=0, amount_cents=321)])
        self.assert_eq(r)
        self.assertEqual(r['affected_count7'], 7)
        self.assertEqual(r['affected_amount30'], 30)
        self.assertEqual(w.snapshot(0), before)

    def test_last_day_boundary(self):
        r = self.w.apply([dict(op='insert', id=8000, account=0, day=89, amount_cents=500)])
        self.assert_eq(r)
        self.assertEqual(r['affected_count7'], 1)
        self.assertEqual(r['affected_amount30'], 1)

    def test_delete_last_event_in_empty_cell(self):
        w = self.w
        w.apply([dict(op='insert', id=8000, account=0, day=0, amount_cents=321)])
        r = w.apply([dict(op='delete', id=8000)])
        self.assert_eq(r)
        self.assertEqual(w.snapshot(0)['feature_sha256'], w.snapshot(2)['feature_sha256'])

    def test_move_old_and_new_account(self):
        w = self.w
        a, d, m = w.get_event(2)
        other = (a + 1) % ACCOUNTS
        r = w.apply([dict(op='update', id=2, account=other, day=89, amount_cents=m)])
        self.assert_eq(r)
        self.assertEqual(r['affected_daily'], sorted([[a, d], [other, 89]]))

    def test_move_same_key_late_value(self):
        w = self.w
        a, d, m = w.get_event(2)
        r = w.apply([dict(op='update', id=2, account=a, day=d, amount_cents=m + 2)])
        self.assert_eq(r)
        self.assertEqual(len(r['affected_daily']), 1)

    def test_no_op(self):
        w = self.w
        a, d, m = w.get_event(2)
        r = w.apply([dict(op='update', id=2, account=a, day=d, amount_cents=m)])
        self.assert_eq(r)
        self.assertEqual(r['incremental']['revised_features'], 0)

    def test_projection_preserving_schema_drift(self):
        w = self.w
        before = w.snapshot(0)
        r = w.apply([], schema=2)
        self.assert_eq(r)
        self.assertEqual(before['feature_sha256'], r['feature_sha256'])
        r = w.apply(
            [
                dict(
                    op='insert',
                    id=8000,
                    account=11,
                    day=80,
                    value_minor=120,
                    note='ignored non-feature metadata',
                )
            ]
        )
        self.assert_eq(r)

    def test_incompatible_schema_rejected(self):
        before = self.w.snapshot(0)
        with self.assertRaises(ValueError):
            self.w.apply([dict(op='insert', id=8000, account=0, day=0, amount_cents=321)], schema=2)
        self.assertEqual(self.w.version, 0)
        self.assertEqual(self.w.snapshot(0), before)

    def test_duplicate_cdc_rejected(self):
        with self.assertRaises(ValueError):
            self.w.apply([dict(op='delete', id=2)] * 2)

    def test_stale_parent(self):
        self.w.apply([])
        with self.assertRaises(ValueError):
            self.w.apply([], expected_parent=0)

    def test_insert_existing(self):
        with self.assertRaises(ValueError):
            self.w.apply([dict(op='insert', id=0, account=1, day=1, amount_cents=4)])

    def test_delete_unknown(self):
        with self.assertRaises(ValueError):
            self.w.apply([dict(op='delete', id=8000)])

    def test_unknown_fields_and_wrong_types(self):
        for value in ['1 OR 1=1', True, -1, 1.2]:
            with self.assertRaises(ValueError):
                self.w.apply([dict(op='insert', id=8000, account=0, day=0, amount_cents=value)])

    def test_rollback_on_oracle_mismatch(self):
        old = self.w.snapshot(0)
        oracle = self.w.oracle
        self.w.oracle = lambda v: []
        with self.assertRaises(AssertionError):
            self.w.apply([dict(op='insert', id=8000, account=0, day=0, amount_cents=321)])
        self.w.oracle = oracle
        self.assertEqual(self.w.version, 0)
        self.assertEqual(self.w.snapshot(0), old)
        self.assertIsNone(self.w.get_event(8000))

    def test_compound_batch(self):
        w = self.w
        r = w.apply(
            [
                dict(op='delete', id=1),
                dict(op='update', id=2, account=8, day=0, amount_cents=0),
                dict(op='insert', id=8000, account=8, day=0, amount_cents=100),
            ]
        )
        self.assert_eq(r)

    def test_successive_snapshots_stable(self):
        w = self.w
        old = [w.snapshot(0)]
        for s in SCENARIOS:
            c, sv = scenario(s, w)
            self.assert_eq(w.apply(c, sv))
            old.append(w.snapshot(w.version))
        self.assertEqual(old, [w.snapshot(v) for v in range(w.version + 1)])

    def test_seeded_heldout_fuzz(self):
        w = self.w
        r = random.Random(9107)
        for i in range(16):
            n = r.randrange(1, 8)
            ids = r.sample(range(w.n), n)
            changes = []
            for eid in ids:
                old = w.get_event(eid)
                if old:
                    changes.append(
                        dict(
                            op='update',
                            id=eid,
                            account=r.randrange(ACCOUNTS),
                            day=r.choice([0, 1, 6, 7, 29, 30, 89]),
                            amount_cents=r.randrange(100000),
                        )
                    )
            self.assert_eq(w.apply(changes))


if __name__ == '__main__':
    unittest.main(verbosity=2)
