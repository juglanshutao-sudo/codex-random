import math
import unittest
from unittest.mock import patch

import crossing as cd


class LocalizerTests(unittest.TestCase):
    def test_reproduces_monotone_cubic_on_nonunit_step(self):
        h = 0.125
        q = lambda t: 2 * t**3 + 3 * t + 7
        v = lambda t: 6 * t**2 + 3
        left, target = 0.25, 0.293
        b = cd.Bracket(left, h, q(left), v(left), q(left+h), v(left+h))
        self.assertAlmostEqual(b.crossing(q(target), "hermite"), target, places=14)
        self.assertGreater(abs(b.crossing(q(target), "linear") - target), 1e-5)

    def test_shared_grid_endpoint_is_counted_once(self):
        left = cd.Bracket(0, 1, 0, 1, 1, 1)
        right = cd.Bracket(1, 1, 1, 1, 2, 1)
        for locator in cd.LOCATORS:
            self.assertEqual(left.crossing(1, locator), 1)
            with self.assertRaises(ValueError):
                right.crossing(1, locator)

    def test_scipy_independent_piecewise_polynomial_roots(self):
        try:
            from scipy.interpolate import CubicHermiteSpline
        except ImportError:
            self.skipTest("optional SciPy cross-check")
        for b in cd.brackets("verlet", 0.123, cd.LEVEL, 1/16, 52):
            pp = CubicHermiteSpline([b.start, b.start + b.step],
                                    [b.q0, b.q1], [b.v0, b.v1])
            roots = pp.solve(cd.LEVEL, extrapolate=False)
            self.assertEqual(len(roots), 1)
            self.assertAlmostEqual(b.crossing(cd.LEVEL, "hermite"), roots[0], places=12)


class TrajectoryTests(unittest.TestCase):
    def test_verlet_matches_closed_form_rotation(self):
        h = 1 / 8
        q, v = 0.3, -0.7
        q0, v0 = q, v
        for _ in range(500):
            q, v = cd.advance("verlet", q, v, h)
        angle = 500 * 2 * math.asin(h / 2)
        factor = math.sqrt(1 - h*h/4)
        self.assertAlmostEqual(q, q0*math.cos(angle) + v0*math.sin(angle)/factor, places=12)
        self.assertAlmostEqual(v, v0*math.cos(angle) - q0*math.sin(angle)*factor, places=12)

    def test_rk4_matches_four_explicit_stages(self):
        h, q, v = 0.17, 0.31, 1.2
        stages = []
        for weight in (0, 0.5, 0.5, 1):
            dq, dv = stages[-1] if stages else (0, 0)
            stages.append((v + h*weight*dv, -q - h*weight*dq))
        for value, initial, slopes in zip(cd.advance("rk4", q, v, h), (q, v), zip(*stages)):
            total = sum(s*k for s, k in zip(slopes, (1, 2, 2, 1)))
            self.assertAlmostEqual(value, initial + h*total/6)

    def test_neighbouring_levels_at_rising_start(self):
        for j in range(cd.PHASES):
            phase = math.tau * (j + 0.5) / cd.PHASES
            if math.cos(phase) <= 0:
                continue
            q = math.sin(phase)
            for level in (math.nextafter(q, -math.inf), q, math.nextafter(q, math.inf)):
                rows = cd.observe('boundary', 'exact', j, level, 1/16)
                self.assertTrue(all(r.status == 'matched' for r in rows))
                self.assertEqual(len(rows), 16)
                self.assertEqual(rows[0].reference < 1e-12, level > q)

    def test_positive_clock_and_crossing_direction(self):
        self.assertEqual(cd.analytic_clock(0, 0, 2), [math.tau, 2*math.tau])
        for j in range(cd.PHASES):
            phase = math.tau * (j + 0.5) / cd.PHASES
            for t in cd.analytic_clock(phase, cd.LEVEL, 8):
                self.assertAlmostEqual(math.sin(t + phase), cd.LEVEL, places=13)
                self.assertGreater(math.cos(t + phase), 0)

    def test_removed_bracket_does_not_reindex_subsequent_cycles(self):
        phase = math.tau * 0.5 / cd.PHASES
        bs = list(cd.brackets("exact", phase, cd.LEVEL, 1/16, 50))
        with patch("crossing.brackets", return_value=bs[:1]+bs[2:8]):
            rows = cd.observe("test", "exact", 0, cd.LEVEL, 1/16)
        for r in rows:
            self.assertEqual(r.status, "missing" if r.event == 2 else "matched")
            if r.status == "matched":
                self.assertLess(abs(r.error), 2e-4)


if __name__ == "__main__":
    unittest.main()
