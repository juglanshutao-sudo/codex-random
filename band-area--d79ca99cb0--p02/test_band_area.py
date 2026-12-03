import math
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

import band_area as b


class AreaTests(unittest.TestCase):
    def test_partial_interval_and_reversed_axis(self):
        x = np.array([0., 1., 3., 7.])
        y = 2 * x + 1
        for a, v in ((x, y), (x[::-1], y[::-1])):
            self.assertAlmostEqual(b.integral(a, v, .5, 4), 19.25)

    def test_folded_duplicate_and_extrapolated_axes_rejected(self):
        for x in ([0, 1, .9, 2], [0, 1, 1, 2], [0, 1, float("nan"), 2]):
            with self.assertRaises(ValueError):
                b.integral(x, [1] * 4, 0, 2)
        with self.assertRaises(ValueError):
            b.integral([1, 2, 3], [1, 1, 1], 0, 2)

    def test_edge_peak_half_area(self):
        self.assertAlmostEqual(b.gaussian_area([(1, 800, 10)], 800, 1000),
                               10 * math.sqrt(math.pi / 2), places=10)

    def test_analytical_truth_matches_adaptive_quadrature(self):
        for peaks, (lo, hi) in b.CASES.values():
            def signal(x):
                return sum(a * math.exp(-.5 * ((x-c)/s)**2) for a, c, s in peaks)
            estimate, _ = quad(signal, lo, hi, epsabs=1e-12)
            self.assertAlmostEqual(b.gaussian_area(peaks, lo, hi), estimate, places=10)

    def test_sparse_reference_for_irregular_edge_spectrum(self):
        x = b.grid("warped")
        y, _, _ = b.simulate(x, b.CASES["edge"][0], 1701)
        n = len(y)
        d = diags([1., -2., 1.], [0, 1, 2], shape=(n-2, n), format="csc")
        for lam in (1e4, 1e5):
            w = np.ones(n)
            for _ in range(50):
                ref = spsolve((lam * (d.T @ d) + diags(w)).tocsc(), w*y)
                updated = np.where(y > ref, .01, .99)
                if np.array_equal(w, updated):
                    break
                w = updated
            else:
                self.fail("Sparse reference failed to converge")
            np.testing.assert_allclose(b.asls(y, lam, .01), ref, atol=1e-8, rtol=0)

    def test_uniform_grid_methods_agree(self):
        x = b.grid("uniform")
        y = .2 + .01 * x + np.exp(-((x - 1200) / 22) ** 2)
        fits = b.estimates(x, y, 1e5, .01)
        np.testing.assert_allclose(fits["asls_index"], fits["asls_uniform"], atol=1e-8)

    def test_exact_affine_zero_penalty_minimizers(self):
        # These have zero residual and zero second-difference penalty at z = y.
        for y in (np.full(15, .1), np.linspace(.1, 2, 361)):
            with self.subTest(length=len(y)):
                z = b.asls(y, 1e5, .01)
                np.testing.assert_allclose(z, y, atol=1e-12, rtol=0)

    def test_nearly_affine_signal_recovers_scaled_reference(self):
        chord = np.linspace(.1, 2, 361)
        wave = np.sin(np.linspace(0, 6, 361))
        n = len(chord)
        d = diags([1., -2., 1.], [0, 1, 2], shape=(n-2, n), format="csc")
        # Solve only the unit-size sinusoid with an independent sparse solver.
        for lam in (1e4, 1e5, 1e6):
            w = np.ones(n)
            for _ in range(50):
                ref = spsolve((lam * (d.T @ d) + diags(w)).tocsc(), w * wave)
                updated = np.where(wave > ref, .01, .99)
                if np.array_equal(w, updated):
                    break
                w = updated
            else:
                self.fail("Sparse reference failed to converge")
            for amp in (1e-8, 1e-10, 1e-12, 1e-14, 1e-15, 1e-16, 1e-17):
                with self.subTest(lam=lam, amp=amp):
                    y = chord + amp * wave
                    z = b.asls(y, lam, .01)
                    np.testing.assert_allclose(z, chord + amp * ref, rtol=0, atol=1e-15)
                    if amp >= 1e-14:
                        self.assertGreater(np.max(abs(z-y)), amp * .1)
                    if amp == 1e-17:
                        np.testing.assert_array_equal(y, chord)
                        np.testing.assert_array_equal(z, chord)

    def test_unstable_solver_still_reports_failure(self):
        # Force the residual signs to alternate throughout the iteration budget.
        signs = iter(([1., -1.] * 25))
        with patch("band_area.solveh_banded",
                   side_effect=lambda lhs, rhs, lower: np.full_like(rhs, 2 * next(signs))):
            with self.assertRaisesRegex(ArithmeticError, "50"):
                b.asls(np.array([0., 1., .5, 0.]), 1e5, .01)

    def test_mirrored_spacing_flips_density_at_fixed_endpoints(self):
        left = b.grid("warped")
        right = b.grid("mirrored")
        np.testing.assert_allclose(np.diff(right), np.diff(left)[::-1], atol=5e-13)
        np.testing.assert_array_equal(left[[0,-1]], right[[0,-1]])

    def test_banded_asls_matches_dense_small_system(self):
        y = np.array([.2, .3, 1.1, .46, .4, .55, .49, .5])
        d = np.diff(np.eye(len(y)), 2, axis=0)
        w = np.ones(len(y))
        for _ in range(50):
            z = np.linalg.solve(np.diag(w) + 22 * d.T @ d, w * y)
            new = np.where(y > z, .06, .94)
            if np.array_equal(w, new):
                break
            w = new
        np.testing.assert_allclose(b.asls(y, 22, .06), z, rtol=1e-10)


if __name__ == "__main__":
    unittest.main()
