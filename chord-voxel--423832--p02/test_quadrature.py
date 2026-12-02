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

    def test_mixed_sign_vertex_has_isolated_point_mass_in_the_samples(self):
        case = trace_file(SCENE.parent / 'vertex.json', 1, True)['rays'][0]
        self.assertEqual(case['integral'], 0)
        self.assertEqual(case['error_bound']['isolated_extrema'], 1)
        self.assertEqual(Fraction(case['error_bound']['squared_physical_bound']), 392)
        self.assertAlmostEqual(case['midpoint'], case['error_bound']['physical_bound'])

    def test_exact_weights_satisfy_variation_bound(self):
        for path in [SCENE, SCENE.parent / 'vertex.json', SCENE.parent / 'sheet.json']:
            for count in range(1, 21):
                for result in trace_file(path, count, True)['rays']:
                    error = sum(Fraction(b['signed_error_weight']) for b in result['bins'])
                    self.assertLessEqual(abs(error), Fraction(result['error_bound']['max_error_weight']))
