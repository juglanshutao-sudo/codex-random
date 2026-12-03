import math
import unittest

from bragg import fit


class MechanismTests(unittest.TestCase):
    def test_two_peaks_in_radians(self):
        angles = [60, 120]
        # D=100 nm, K=1, wavelength=0.2 nm, 500 microstrain.
        widths = [(0.002 + 0.002 * s) / c for s, c in
                  [(0.5, math.sqrt(3) / 2), (math.sqrt(3) / 2, 0.5)]]
        result = fit(angles, widths, 0.2)
        self.assertEqual(result.reason, 'ok')
        self.assertAlmostEqual(result.size_nm, 100)
        self.assertAlmostEqual(result.strain_ue, 500)

    def test_single_peak(self):
        result = fit([120], [0.004], 0.2, single=True)
        self.assertAlmostEqual(result.size_nm, 100)
        self.assertEqual(result.strain_ue, 0)

    def test_repeated_angles(self):
        self.assertEqual(fit([60, 60], [0.002, 0.003], 0.2).reason, 'degenerate_angles')

    def test_zero_corrected_width(self):
        self.assertEqual(fit([30, 60], [0, 0.003], 0.2).reason, 'nonpositive_width')

    def test_intercept_and_strain_failures(self):
        self.assertEqual(fit([30, 60], [0.0001, 0.005], 0.2).reason, 'nonpositive_intercept')
        result = fit([30, 60], [0.003, 0.001], 0.2)
        self.assertEqual(result.reason, 'negative_strain')
        self.assertLess(result.strain_ue, 0)


if __name__ == '__main__':
    unittest.main()
