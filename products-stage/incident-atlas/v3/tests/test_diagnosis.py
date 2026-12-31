import unittest
from itertools import combinations
from copy import deepcopy
from cluster import Cluster, SERVICES
from diagnosis import investigate, inspect, wilson
from retrospective import load, review, evaluate_all
from ordered import investigate_ordered


class ActualProcesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cluster = Cluster().__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.cluster.__exit__(None, None, None)

    def test_twenty_process_masked_chain_and_repeat_confidence(self):
        run = self.cluster.runner(['s02', 's04', 's14'])
        result = investigate(run)
        self.assertEqual(result['status'], 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE')
        self.assertEqual(result['one_minimal'], ['s02', 's04', 's14'])
        self.assertEqual(result['baseline']['trials'][0]['leaf_baseline'], ['s02', 's14'])
        self.assertEqual(result['leaf_substitution_comparison']['state'], 'FAILURE')
        self.assertEqual(result['leaf_substitution_comparison']['substitution_count'], 2)
        self.assertEqual(len(self.cluster.processes), 20)
        self.assertEqual(len(set(self.cluster.ports.values())), 20)
        self.assertLessEqual(result['executions'], 180)
        self.assertEqual(result['executions'], sum(g['repeats'] for g in result['trial_groups']))
        for group in result['trial_groups']:
            self.assertEqual(len(group['trials']), group['repeats'])
            self.assertEqual(
                group['wilson95_descriptive'], wilson(group['successes'], group['repeats'])
            )

    def test_exhaustive_independent_small_oracle(self):
        allowed = ('s02', 's04', 's14')
        run = self.cluster.runner(['s02', 's04'])
        result = investigate(run, allowed, max_executions=90)
        self.assertEqual(result['status'], 'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE')
        winners = []
        # Independently enumerate all eight subsets; judge raw HTTP statuses,
        # not the scalable algorithm's scoring or selection.
        for size in range(len(allowed) + 1):
            for subset in combinations(allowed, size):
                packets = [run(subset, k) for k in range(3)]
                self.assertTrue(all(inspect(packet)['complete'] for packet in packets))
                if all(all(o['status'] == 200 for o in packet['outcomes']) for packet in packets):
                    winners.append(subset)
        minima = [list(s) for s in winners if not any(set(t) < set(s) for t in winners)]
        self.assertEqual(minima, [result['one_minimal']])

    def test_missing_and_flaky_review(self):
        missing = investigate(self.cluster.runner(['s04'], mask=['s06']))
        self.assertEqual(missing['status'], 'REVIEW')
        self.assertIn('visibility', missing['reason'])
        flaky = investigate(self.cluster.runner(flaky='s02'))
        self.assertEqual(flaky['status'], 'REVIEW')
        self.assertIn('mixed', flaky['reason'])
        self.assertEqual(flaky['trial_groups'][0]['successes'], 1)

    def test_budget_counts_baseline_and_repeats(self):
        r = investigate(self.cluster.runner(['s04']), max_executions=3)
        self.assertEqual(r['status'], 'REVIEW')
        self.assertEqual(r['executions'], 3)
        self.assertIn('budget', r['reason'])

    def test_healthy_and_broken_parent_marker(self):
        run = self.cluster.runner()
        self.assertEqual(investigate(run)['status'], 'NO_FAILURE_OBSERVED')
        packet = run((), 0)
        self.assertTrue(inspect(packet)['complete'])
        altered = deepcopy(packet)
        child = next(s for s in altered['spans'] if s['parent_id'])
        child['parent_id'] = '0' * 16
        self.assertFalse(inspect(altered)['complete'])

    def test_stateful_order_and_nonmonotonic_counterexamples(self):
        run = self.cluster.stateful_runner()
        good = ('s02', 's04', 's14')
        packets = [
            run(seq, k)
            for k, seq in enumerate([good, tuple(reversed(good)), good + ('s07',), good])
        ]
        outcomes = [inspect(packet) for packet in packets]
        self.assertTrue(all(r['complete'] for r in outcomes))
        self.assertEqual([r['failed_routes'] == 0 for r in outcomes], [True, False, False, True])
        self.assertEqual(len({r['reset_sha256'] for r in outcomes}), 1)
        self.assertEqual(len({p['final_state_sha256'] for p in (packets[0], packets[3])}), 1)
        result = investigate_ordered(run)
        self.assertEqual(result['status'], 'REPEATED_ORDERED_SEQUENCE')
        self.assertEqual(result['ordered_sequence'], list(good))
        self.assertEqual(result['reverse_state'], 'FAILURE')
        self.assertEqual(result['strict_superset_state'], 'FAILURE')
        self.assertEqual(result['leaf_substitution_comparison']['state'], 'FAILURE')
        self.assertEqual(
            len({t['reset_sha256'] for g in result['trial_groups'] for t in g['trials']}), 1
        )
        self.assertLessEqual(result['executions'], result['max_executions'])
        self.assertEqual(sum(g['repeats'] for g in result['trial_groups']), result['executions'])
        limited = investigate_ordered(run, max_executions=3)
        self.assertEqual(limited['status'], 'REVIEW')
        self.assertEqual(limited['executions'], 3)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.cluster.runner(['foreign'])
        with self.assertRaises(ValueError):
            investigate(self.cluster.runner(), ['foreign'])
        with self.assertRaises(ValueError):
            investigate(self.cluster.runner(), repeats=1)


class PublicNoticeReplay(unittest.TestCase):
    def test_asof_prevents_future_attribution(self):
        records = load()
        for item in records:
            first = review(item, item['observations'][0]['published_at'])
            self.assertEqual(first['status'], 'REVIEW')
            self.assertIsNone(first['attribution'])
            self.assertEqual(len(first['visible_observations']), 1)
            final = review(item, item['observations'][-1]['published_at'])
            self.assertEqual(final['status'], 'PROVIDER_FINAL_ATTRIBUTION')
            self.assertFalse(final['independent_causal_validation'])
        all_rows = evaluate_all()
        self.assertEqual(len(all_rows), 16)
        self.assertEqual(sum(x['status'] == 'REVIEW' for x in all_rows), 11)

    def test_correlated_and_synthetic_contradiction(self):
        row = load()[0]
        early = review(row, row['observations'][1]['published_at'])
        self.assertEqual(len(early['correlated_signal_groups']), 1)
        altered = deepcopy(row)
        new = deepcopy(altered['observations'][-1])
        new['id'] = 'synthetic-test-conflict'
        new['asserted_class'] = 'REGIONAL_NETWORK_CAPACITY'
        new['summary'] = 'Synthetic contradiction for unit testing only.'
        altered['observations'].append(new)
        r = review(altered, new['published_at'])
        self.assertEqual(r['status'], 'REVIEW')
        self.assertIsNone(r['attribution'])

    def test_bad_timestamps_and_duplicate_rows(self):
        with self.assertRaises(ValueError):
            review(load()[0], 'garbage')
        item = load()[0]
        item['observations'].append(item['observations'][0])
        with self.assertRaises(ValueError):
            review(item, '2026-12-30T00:00:00Z')


if __name__ == '__main__':
    unittest.main()
