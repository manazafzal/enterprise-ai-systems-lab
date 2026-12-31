"""Ordinary timestamp input and same-second evidence chronology."""

import unittest
from copy import deepcopy
from retrospective import load, review


class NoticeOrder(unittest.TestCase):
    def test_date_only_rejected_as_input_error(self):
        with self.assertRaises(ValueError):
            review(load()[0], '2026-12-30Z')

    def test_fractional_seconds_in_chronological_order(self):
        incident = deepcopy(load()[0])
        older, newer = deepcopy(incident['observations'][:2])
        older['published_at'] = '2026-01-01T00:00:00Z'
        newer['published_at'] = '2026-01-01T00:00:00.100Z'
        incident['observations'] = [newer, older]
        report = review(incident, newer['published_at'])
        self.assertEqual(
            [r['id'] for r in report['visible_observations']], [older['id'], newer['id']]
        )
