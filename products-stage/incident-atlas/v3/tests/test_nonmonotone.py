"""A smaller successful subset need not be reachable by any one deletion."""

import unittest
from unittest.mock import patch
from minimality_reference import reference


class NonMonotone(unittest.TestCase):
    def test_single_deletion_is_not_arbitrary_subset_minimality(self):
        def run(items, repeat):
            success = set(items) in ({'a'}, {'a', 'b', 'c'})
            return {'outcomes': [{'status': 200 if success else 500}]}

        with patch(
            'minimality_reference.inspect',
            return_value={
                'complete': True,
                'reset_sha256': 'same',
                'trace_sha256': 'fixture',
                'elapsed_ms': 0,
            },
        ):
            result = reference(run, ('a', 'b', 'c'))
            self.assertEqual(result['executions'], 24)
            self.assertEqual(result['minimum_witnesses'], [['a']])
            self.assertEqual(result['one_minimal_witnesses'], [['a'], ['a', 'b', 'c']])
