"""AI-run operator scenarios: malformed local collector data and interrupted probes."""

from copy import deepcopy
import unittest
from cluster import ROUTES
from diagnosis import inspect, investigate
from ordered import investigate_ordered


def fixture():
    spans = []
    outcomes = []
    for route in ROUTES:
        outcomes.append({'route': route[0], 'status': 200, 'visited': list(route)})
        for i, service in enumerate(route):
            spans.append(
                {
                    'service': service,
                    'trace_id': route[0],
                    'span_id': service,
                    'parent_id': route[i - 1] if i else None,
                    'start_ns': i + 1,
                    'end_ns': 100 - i,
                    'status': 'OK',
                    'attributes': {'atlas.fixture_trial': 'local'},
                }
            )
    return {
        'trial': 'local',
        'outcomes': outcomes,
        'spans': spans,
        'emitted_count': len(spans),
        'elapsed_ms': 1.0,
        'reset_verified': True,
        'reset_sha256': 'baseline',
        'final_state_sha256': 'baseline',
        'transitions': [],
    }


class OperatorInputs(unittest.TestCase):
    def test_valid_control(self):
        self.assertTrue(inspect(fixture())['complete'])
        self.assertEqual(investigate(lambda *_: fixture())['status'], 'NO_FAILURE_OBSERVED')

    def test_bad_collector_shapes_are_reviewed(self):
        scenarios = []
        for field in ('outcomes', 'spans', 'elapsed_ms', 'reset_sha256', 'trial', 'emitted_count'):
            malformed = fixture()
            del malformed[field]
            scenarios.append((f'missing-{field}', malformed))
        for field, value in [
            ('outcomes', None),
            ('spans', 'broken'),
            ('elapsed_ms', float('nan')),
            ('emitted_count', True),
            ('reset_sha256', None),
            ('transitions', [None]),
        ]:
            malformed = fixture()
            malformed[field] = value
            scenarios.append((f'bad-{field}', malformed))
        for field, value in [
            ('attributes', None),
            ('start_ns', 'bad'),
            ('trace_id', []),
            ('parent_id', {}),
        ]:
            malformed = fixture()
            malformed['spans'][1][field] = value
            scenarios.append((f'bad-span-{field}', malformed))
        for field, value in [('visited', None), ('route', []), ('status', True)]:
            malformed = fixture()
            malformed['outcomes'][0][field] = value
            scenarios.append((f'bad-outcome-{field}', malformed))
        scenarios.extend([('null-packet', None), ('list-packet', [])])
        for name, packet in scenarios:
            with self.subTest(case=name):
                self.assertFalse(inspect(packet)['complete'])
                for engine in (investigate, investigate_ordered):
                    result = engine(lambda *_: packet)
                    self.assertEqual(result['status'], 'REVIEW')
                    self.assertEqual(result['executions'], 3)
                    self.assertEqual(len(result['trial_groups'][0]['trials']), 3)

    def test_interruptions_record_attempts(self):
        for error in (
            TimeoutError('local response timed out'),
            OSError('local reader closed'),
            ValueError('collector packet could not be decoded'),
            RuntimeError('local reset failed'),
        ):
            for engine in (investigate, investigate_ordered):
                with self.subTest(error=type(error).__name__, engine=engine.__name__):
                    calls = []

                    def run(actions, repeat):
                        calls.append(repeat)
                        if repeat == 1:
                            raise error
                        return fixture()

                    result = engine(run, max_executions=3)
                    self.assertEqual(result['status'], 'REVIEW')
                    self.assertEqual(result['executions'], 3)
                    self.assertEqual(calls, [0, 1, 2])
                    self.assertEqual(len(result['trial_groups'][0]['trials']), 3)
                    self.assertFalse(result['trial_groups'][0]['trials'][1]['complete'])

    def test_budget_not_boolean_or_fraction(self):
        for engine in (investigate, investigate_ordered):
            for budget in (True, 3.5):
                with self.subTest(engine=engine.__name__, budget=budget):
                    with self.assertRaises(ValueError):
                        engine(lambda *_: fixture(), max_executions=budget)


if __name__ == '__main__':
    unittest.main()
