import math
import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

try:
    from ratio import delta, fieller
except ImportError:
    delta = fieller = None


class RatioTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(fieller, "the Fieller set solver is required")

    def test_exact_shapes(self):
        cases = [
            (2, 0, "bounded", -1/math.sqrt(3), 1/math.sqrt(3)),
            (0, 2, "disconnected", -math.sqrt(3), math.sqrt(3)),
            (0, 0, "all", -math.inf, math.inf),
            (1, 2, "right_ray", .75, math.inf),
            (-1, 2, "left_ray", -math.inf, -.75),
            (1, 0, "all", -math.inf, math.inf),
        ]
        for x, y, kind, lower, upper in cases:
            with self.subTest(x=x, y=y):
                fit = fieller(x, y, z=1)
                self.assertEqual(fit.names.item(), kind)
                np.testing.assert_allclose([fit.lower, fit.upper], [lower, upper], atol=1e-14)

    def test_denominator_crossing_threshold(self):
        x = np.array([np.nextafter(1., 0.), 1., np.nextafter(1., 2.)])
        np.testing.assert_array_equal(fieller(x, 2, z=1).names,
                                      ['disconnected', 'right_ray', 'bounded'])

    def test_sign_and_scale(self):
        plain = fieller(2, 1, corr=.6, z=1)
        scaled = fieller(6, .5, sx=3, sy=.5, corr=.6, z=1)
        np.testing.assert_allclose([scaled.lower, scaled.upper],
                                   np.array([plain.lower, plain.upper]) / 6)
        reflected = fieller(2, -1, corr=-.6, z=1)
        np.testing.assert_allclose([reflected.lower, reflected.upper], [-plain.upper, -plain.lower])
        self.assertTrue(plain.contains(0))
        self.assertFalse(plain.contains(2))

    def test_delta_covariance(self):
        lower, upper = delta(2, 2, corr=.5, z=1)
        self.assertAlmostEqual(float(lower), .5)
        self.assertAlmostEqual(float(upper), 1.5)
        self.assertTrue(np.isnan(delta(0, 2)[0]))

    def test_nearly_tangent_ellipse_in_both_directions(self):
        x = math.nextafter(1., 0.)
        # The first ellipse just excludes the origin. The second touches it.
        for corr, y, expected in ((.8, .8000000089406967, 'disconnected'),
                                  (x, 1., 'all')):
            result = fieller([x, 2.], [y, 1.], corr=corr, z=1)
            self.assertEqual(result.names[0], expected)
            self.assertEqual(result.names[1], 'bounded')

    def test_too_narrow_for_numeric_endpoints_is_explicit(self):
        import compass
        with self.assertRaisesRegex(ValueError, 'confidence.*precision'):
            compass.describe(2., 1., 1., 1., 0., 1e-40)

    def test_invalid_inputs(self):
        for kwargs in ({'corr':1}, {'sx':0}, {'sy':float('nan')}, {'z':-1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                fieller(1, 1, **kwargs)
        with self.assertRaises(ValueError):
            fieller(float('inf'), 1)

    def test_tiny_positive_confidence_at_cli(self):
        out = subprocess.run([sys.executable, str(Path(__file__).with_name('compass.py')),
                              'case', '--x', '2', '--y', '1', '--confidence', '1e-18'],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        result = json.loads(out.stdout)
        lower, upper = map(Decimal, result['fieller'][0])
        self.assertLess(lower, Decimal('.5'))
        self.assertGreater(upper, Decimal('.5'))
        self.assertEqual(result['topology'], 'bounded')

    def test_central_mass_matches_erf(self):
        import compass
        self.assertTrue(hasattr(compass, 'critical_value'))
        for mass in (1e-18, 1e-10, 1e-5, .01, .5, .95, math.nextafter(1., 0.)):
            z = compass.critical_value(mass)
            actual = math.erf(float(z)/math.sqrt(2))
            self.assertTrue(math.isclose(actual, mass, rel_tol=2e-14), (mass, actual))

    def test_cli_rejects_invalid_uncertainty(self):
        p = subprocess.run([sys.executable, str(Path(__file__).with_name('compass.py')),
                            'case', '--x','1','--y','2','--sx','-1'], capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertNotIn('Traceback', p.stderr.decode())

if __name__ == '__main__':
    unittest.main()
