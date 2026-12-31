import unittest
from copy import deepcopy
from cluster import Cluster
from diagnosis import investigate
from ordered import investigate_ordered
from minimality_reference import reference


class Minimality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Cluster().__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None, None, None)

    def test_alternatives_and_canonical_order(self):
        run = self.c.alternative_runner()
        reg = ('s02', 's04', 's14')
        oracle = reference(run, reg)
        self.assertEqual(oracle['minimum_witnesses'], [['s02']])
        self.assertEqual(oracle['one_minimal_witnesses'], [['s02'], ['s04', 's14']])
        self.assertEqual(oracle['executions'], 24)
        for order in (reg, reg[::-1]):
            actual = investigate(run, order)
            self.assertIn(actual['one_minimal'], oracle['one_minimal_witnesses'])
            self.assertEqual(
                actual['executions'], sum(g['repeats'] for g in actual['trial_groups'])
            )
        limited = reference(run, reg, budget=6)
        self.assertEqual(limited['status'], 'REVIEW')
        self.assertIsNone(limited['minimum_count'])
        self.assertEqual(limited['remaining_candidates'], 6)

    def test_ordered_incomplete_ledger(self):
        run = self.c.stateful_runner()

        def missing(seq, repeat):
            p = deepcopy(run(seq, repeat))
            p['spans'].pop()
            return p

        out = investigate_ordered(missing)
        self.assertEqual(out['status'], 'REVIEW')
        self.assertEqual(out['executions'], sum(g['repeats'] for g in out['trial_groups']))
        self.assertTrue(all(not t['complete'] for t in out['trial_groups'][0]['trials']))
        self.assertEqual(out['trial_groups'][0]['state'], 'REVIEW')
