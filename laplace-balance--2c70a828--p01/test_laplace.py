import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal as D, localcontext
from fractions import Fraction
from pathlib import Path

from laplace import analytic, decimal_replay, point, survey, weights

ROOT = Path(__file__).resolve().parent


class InversionTests(unittest.TestCase):
    def test_exact_constant_inverse_and_small_coefficients(self):
        self.assertEqual(weights(4), (-2, 26, -48, 24))
        for order in range(2, 49, 2):
            # F(s)=1/s makes the numerical result independent of t and log(2).
            self.assertEqual(sum(w / k for k, w in enumerate(weights(order), 1)), Fraction(1))
            self.assertEqual(sum(weights(order)), 0)

    def test_external_same_degree_and_complex_contour(self):
        references = json.loads((ROOT / 'evidence/reference.json').read_text())['rows']
        self.assertEqual(len(references), 60)
        # Library working precision changes with degree; low-order rounded results
        # have fewer significant digits than the strings in the reference export.
        tolerances = {8: '1e-8', 16: '1e-14', 24: '1e-19', 32: '1e-25', 40: '1e-31'}
        for r in references:
            row = point(r['name'], r['time'], r['order'], 60)
            self.assertLess(abs(D(row['replay_150']) - D(r['mpmath_stehfest'])), D(tolerances[r['order']]))
            self.assertLess(abs(D(row['truth']) - D(r['dehoog_50'])), D('1e-43'))

    def test_reference_guard_digits_and_near_zero(self):
        with localcontext() as ctx:
            ctx.prec = 180
            for time in ('0.001', '3.141592653589793238462643383279502884', '32'):
                for name in ('decay', 'double_pole', 'sine'):
                    row = point(name, time, 48, 120)
                    extra, _ = decimal_replay(name, D(time), weights(48), 180)
                    self.assertLess(abs(D(row['replay_150']) - extra), D('1e-118'))
            self.assertLess(abs(analytic('sine', D('3.141592653589793238462643383279502884'))), D('1e-36'))

    def test_near_zero_significant_digits_against_external_fixtures(self):
        external = json.loads((ROOT / 'evidence/v2/near-zero.json').read_text())
        with localcontext() as ctx:
            ctx.prec = 170
            for r in external['rows']:
                row = point('sine', r['time'], 40, 60)
                expected = D(r['expected_170_digits'])
                self.assertLess(abs(D(row['truth']) / expected - 1), D('5e-150'))
                self.assertGreater(row['truth_accuracy']['working_digits'], 180)

    def test_exported_totals_are_exact_sums_of_rows(self):
        output = survey(60)
        summary = output['summary']
        for strategy in ('double', 'fsum', 'decimal'):
            def reference(rows):
                return sum(Fraction(row['methods'][strategy]['abs_error']) for row in rows)
            self.assertEqual(Fraction(summary['total_abs_error'][strategy]), reference(output['rows']))
            for trajectory in summary['trajectories']:
                subset = [row for row in output['rows'] if (row['family'], row['time']) ==
                          (trajectory['family'], trajectory['time'])]
                metrics = trajectory['best'][strategy]
                self.assertEqual(metrics['points'], len(subset))
                self.assertEqual(Fraction(metrics['total_abs_error']), reference(subset))

    def test_design_and_reproducible_classification(self):
        result = survey(60)
        self.assertEqual(270, len(result['rows']))
        self.assertEqual(15, len(result['summary']['trajectories']))
        self.assertEqual(3, len(result['summary']['h2']['cases']))
        self.assertEqual(270, sum(result['summary']['fsum_vs_double'].values()))
        self.assertIsNone(survey(16)['summary']['h2']['supported'])

    def test_invalid_input_preserves_prior_export(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'point.json'
            for time, order in [('1', '15'), ('NaN', '4'), ('0', '4'), ('33', '4')]:
                target.write_text('old')
                run = subprocess.run([sys.executable, str(ROOT/'laplace.py'), 'point', 'sine', time,
                                      '--order', order, '--out', str(target)], capture_output=True)
                self.assertEqual(run.returncode, 2)
                self.assertNotIn(b'Traceback', run.stderr)
                self.assertEqual(target.read_text(), 'old')


if __name__ == '__main__':
    unittest.main()
