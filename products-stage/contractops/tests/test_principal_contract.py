"""Regression checks for explicit principal validity, local fictional fixture only."""

import unittest
from core import AUTH, GENERIC_REVIEW, solve, task_delta


ARGS = ('basic', '2026-12-01', '2026-12-01', '2026-12-01')


class PrincipalContract(unittest.TestCase):
    def deny(self, **kwargs):
        result = solve(*ARGS, **kwargs)
        self.assertEqual(result['decision'], 'REVIEW')
        self.assertEqual(result['reason'], GENERIC_REVIEW)
        for field in ('fields', 'citations', 'graph', 'retrieval'):
            self.assertFalse(result[field])

    def test_omitted_fixture_principal_and_explicit_valid_identical(self):
        self.assertEqual(solve(*ARGS), solve(*ARGS, auth=AUTH))
        self.assertNotEqual(solve(*ARGS)['decision'], 'REVIEW')

    def test_explicit_empty_cannot_inherit_default_fixture_principal(self):
        for principal in ({}, False, [], ''):
            with self.subTest(principal=principal):
                self.deny(auth=principal)

    def test_principal_groups_require_unambiguous_sequence(self):
        for groups in ('procurement', ['procurement', 'procurement'], [{'role': 'procurement'}]):
            with self.subTest(groups=groups):
                self.deny(auth={**AUTH, 'groups': groups})

    def test_principal_requires_exact_positive_integer_epoch(self):
        for epoch in (True, 0, -1, 1.5, '1'):
            with self.subTest(epoch=epoch):
                self.deny(auth={**AUTH, 'epoch': epoch})

    def test_explicit_malformed_current_principal_never_releases_source(self):
        for principal in ({}, True, {**AUTH, 'groups': 'procurement'}):
            with self.subTest(principal=principal):
                self.deny(current_auth=principal)

    def test_delta_with_missing_authorization_is_empty_review(self):
        result = task_delta(
            'basic', '2026-12-01', '2026-12-01', '2026-12-01', '2026-12-01', '2026-12-01', auth={}
        )
        self.assertEqual(result['decision'], 'REVIEW')
        self.assertEqual(result['changes'], [])
        self.assertEqual(result['confirmers'], [])
