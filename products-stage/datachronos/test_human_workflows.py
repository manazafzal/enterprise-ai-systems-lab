"""AI-executed local synthetic workflow checks; no external action."""

import tempfile, unittest, os, time
from pathlib import Path
from collections import defaultdict
from engine import Warehouse, ACCOUNTS, DAYS


def independent(events):
    d = defaultdict(lambda: [0, 0])
    for a, day, amount in events.values():
        d[a, day][0] += 1
        d[a, day][1] += amount
    return [
        (
            a,
            day,
            *d[a, day],
            sum(d[a, i][0] for i in range(max(0, day - 6), day + 1)),
            sum(d[a, i][1] for i in range(max(0, day - 29), day + 1)),
        )
        for a in range(ACCOUNTS)
        for day in range(DAYS)
    ]


def change(op, id, a, d, m, schema=1):
    return dict(
        op=op, id=id, account=a, day=d, **{'amount_cents' if schema == 1 else 'value_minor': m}
    )


class HumanWorkflows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / 'synthetic.sqlite')
        self.w = Warehouse(self.path, n=80, seed=117)

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()

    def test_workflow(self):
        baseline = self.w.snapshot(0)
        data = {
            i: (a, d, m)
            for i, a, d, m in self.w.db.execute(
                'SELECT event_id,account,day,amount_cents FROM event_revision'
            )
        }
        histories = {0: independent(data)}
        self.assertEqual(self.w.features(0), histories[0])
        batches = [
            (
                [
                    change('insert', 100, 5, 0, 0),
                    change('insert', 101, 5, 6, 999999),
                    change('insert', 102, 5, 29, 1_000_000),
                ],
                1,
                'incremental',
            ),
            ([change('update', 101, 6, 89, 1_000_000), dict(op='delete', id=100)], 1, 'full'),
            ([], 2, 'incremental'),
            (
                [change('update', 102, 5, 30, 12345, 2), change('insert', 103, 119, 89, 1, 2)],
                2,
                'incremental',
            ),
            ([dict(op='delete', id=102)], 2, 'full'),
        ]
        for version, (batch, schema, strategy) in enumerate(batches, 1):
            prior_ts = self.w.db.execute(
                'SELECT recorded_at_us FROM snapshot WHERE version=?', (version - 1,)
            ).fetchone()[0]
            plan = self.w.plan(batch, schema, strategy)
            receipt = self.w.apply(
                batch,
                schema,
                expected_parent=version - 1,
                strategy=strategy,
                approved_hash=plan['plan_sha256'],
            )
            for x in batch:
                if x['op'] == 'delete':
                    del data[x['id']]
                else:
                    data[x['id']] = (
                        x['account'],
                        x['day'],
                        x.get('amount_cents', x.get('value_minor')),
                    )
            histories[version] = independent(data)
            self.assertEqual(self.w.features(version), histories[version])
            self.assertTrue(receipt['equal'])
            self.assertEqual(self.w.known_version(prior_ts), version - 1)
            self.assertEqual(self.w.known_version(receipt['recorded_at_us']), version)
            self.assertEqual(
                self.w.as_of(5, 29, prior_ts)['values'], histories[version - 1][5 * DAYS + 29][2:]
            )
            self.assertEqual(self.w.audit(version)['result'], 'PASS')
        self.w.close()
        self.w = Warehouse(self.path)
        self.assertEqual(self.w.version, 5)
        self.assertEqual(self.w.snapshot(0), baseline)
        for v, h in histories.items():
            self.assertEqual(self.w.features(v), h)

    def test_invalid_and_stale_leave_unchanged(self):
        initial = self.w.snapshot(0)
        cases = [
            [change('insert', 100, 120, 0, 1)],
            [change('insert', 100, 0, 90, 1)],
            [change('insert', 100, 0, -1, 1)],
            [change('insert', 100, 0, 0, -1)],
            [change('insert', 100, 0, 0, 1.2)],
            [change('insert', 100, 0, 0, True)],
            [change('insert', 0, 0, 0, 1)],
            [change('update', 100, 0, 0, 1)],
            [dict(op='delete', id=100)],
            [change('insert', 100, 0, 0, 1), change('insert', 100, 0, 0, 2)],
            [change('insert', 100, 0, 0, 1), change('insert', 101, 0, 0, 10**7)],
        ]
        for batch in cases:
            with self.subTest(batch=batch):
                with self.assertRaises(ValueError):
                    self.w.apply(batch)
                self.assertEqual(self.w.snapshot(0), initial)
                self.assertEqual(self.w.version, 0)
        self.w.apply([change('insert', 100, 0, 0, 1)])
        with self.assertRaises(ValueError):
            self.w.apply([], expected_parent=0)
        with self.assertRaises(ValueError):
            self.w.apply([], expected_parent=True)
        self.assertEqual(self.w.version, 1)

    def test_adaptive_preview_requires_planner(self):
        with self.assertRaises(ValueError):
            self.w.plan([], strategy='adaptive')


if __name__ == '__main__':
    unittest.main(verbosity=2)
