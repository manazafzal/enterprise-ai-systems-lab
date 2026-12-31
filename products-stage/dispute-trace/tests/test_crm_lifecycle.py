"""Independent case lifecycle transition tests; invented event data."""

import unittest
from engine import analyze, hash_
from fixtures import case


class CRMLifecycle(unittest.TestCase):
    def classify(self, events):
        return analyze(case('lifecycle-regression', events, 'unused')['case'])

    def test_no_crm_closure_required_for_customer_confirmation(self):
        result = self.classify([('opened', 0), ('ai_answer', 1), ('customer_confirmed', 2)])
        self.assertEqual(result['state'], 'CUSTOMER_CONFIRMED')

    def test_valid_closure_and_reopen_retains_new_confirmation(self):
        result = self.classify(
            [
                ('opened', 0),
                ('ai_answer', 1),
                ('crm_closed', 2),
                ('crm_reopened', 3),
                ('ai_answer', 4),
                ('customer_confirmed', 5),
                ('crm_closed', 6),
            ]
        )
        self.assertEqual(result['state'], 'CUSTOMER_CONFIRMED')
        self.assertNotIn('CRM_LIFECYCLE_UNVERIFIED', result['gaps'])

    def lifecycle_hold(self, events):
        result = self.classify(events)
        self.assertEqual(result['state'], 'INSUFFICIENT_EVIDENCE')
        self.assertEqual(result['review'], 'REVIEW')
        self.assertIn('CRM_LIFECYCLE_UNVERIFIED', result['gaps'])
        self.assertEqual(result['first_missing_evidence']['code'], 'CRM_LIFECYCLE_UNVERIFIED')
        self.assertEqual(
            result['packet_digest'],
            hash_({key: value for key, value in result.items() if key != 'packet_digest'}),
        )

    def test_reopen_without_prior_close_withholds_even_later_confirmation(self):
        self.lifecycle_hold(
            [('opened', 0), ('crm_reopened', 1), ('ai_answer', 2), ('customer_confirmed', 3)]
        )

    def test_repeated_distinct_closures_withhold(self):
        self.lifecycle_hold(
            [
                ('opened', 0),
                ('ai_answer', 1),
                ('customer_confirmed', 2),
                ('crm_closed', 3),
                ('crm_closed', 4),
            ]
        )

    def test_repeated_distinct_reopens_withhold(self):
        self.lifecycle_hold(
            [
                ('opened', 0),
                ('ai_answer', 1),
                ('crm_closed', 2),
                ('crm_reopened', 3),
                ('crm_reopened', 4),
                ('ai_answer', 5),
                ('customer_confirmed', 6),
            ]
        )

    def test_exact_duplicate_close_remains_idempotent(self):
        c = case(
            'duplicate-lifecycle', [('opened', 0), ('ai_answer', 1), ('crm_closed', 3)], 'unused'
        )['case']
        before = analyze(c)
        c['events'].append(c['events'][-1].copy())
        self.assertEqual(analyze(c), before)
