import unittest
from fractions import Fraction
from pathlib import Path
from chord import trace_file

SCENE = Path(__file__).parent / 'examples/alias.json'


class AuditTests(unittest.TestCase):
    def test_counterexample_and_bin_reconciliation(self):
        for n, expected in [(4, 4), (8, 0), (16, 4)]:
            for result in trace_file(SCENE, n, True)['rays']:
                self.assertEqual(result['integral'], 4)
                self.assertEqual(result['midpoint'], expected)
                errors = [Fraction(row['signed_error_weight']) for row in result['bins']]
                self.assertEqual(16 * sum(errors), expected - 4)
