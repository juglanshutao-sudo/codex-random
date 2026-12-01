import math
import unittest

import numpy as np

import clock


class PendulumTests(unittest.TestCase):
    def test_period_agrees_with_independent_agm(self):
        for amplitude in (0.01, 0.3, 2.5, 3.12, math.pi - 1e-8):
            a, b = 1.0, math.cos(amplitude / 2)
            for _ in range(12):
                a, b = (a + b) / 2, math.sqrt(a * b)
            self.assertAlmostEqual(clock.period(amplitude), 2 * math.pi / a, places=10)

    def test_force_work_and_horizon(self):
        for method, steps in [('euler', 128), ('verlet', 127), ('rk4', 32)]:
            tr = clock.integrate(method, 1.5, 2, 64)
            self.assertEqual(tr.calls, 128)
            self.assertEqual(len(tr.t), steps + 1)
            self.assertEqual(tr.t[-1], 2 * clock.period(1.5))

    def test_small_motion_at_quarter_period(self):
        for method in clock.METHODS:
            tr = clock.integrate(method, 0.3, 2, 1024)
            event = clock.crossings(tr)[0]
            self.assertLess(abs(event / clock.period(0.3) - 0.25), 0.001)
            self.assertTrue(np.all(np.isfinite(tr.q)))

    def test_nonlinear_rk4_against_independent_trajectory(self):
        from scipy.integrate import solve_ivp
        amplitude = 2.5
        tr = clock.integrate('rk4', amplitude, 1, 1024)
        ref = solve_ivp(lambda t, z: [z[1], -math.sin(z[0])], [0, tr.t[-1]],
                        [amplitude, 0], t_eval=tr.t, rtol=1e-12, atol=1e-14, method='DOP853')
        self.assertLess(np.max(np.abs(tr.q - ref.y[0])), 1e-6)
        self.assertLess(np.max(np.abs(tr.p - ref.y[1])), 1e-6)

    def test_relative_energy_matches_small_angle_limit_at_subnormal_energy(self):
        for name in clock.METHODS:
            measured = []
            for angle in (1e-8, 4e-162):
                tr = clock.integrate(name, angle, 8, 256)
                metrics, _ = clock.diagnose(tr, angle, 8)
                measured.append(metrics["max_rel_energy_error"])
            with self.subTest(method=name):
                self.assertAlmostEqual(*measured, places=12)

    def test_mean_clips_linear_data_at_both_edges(self):
        t = np.array([0, 2, 4, 7.0])
        self.assertAlmostEqual(clock.window_mean(t, 2*t - 3, 1.5, 5), 3.5)

    def test_invalid_inputs(self):
        for args in [('rk4', math.pi, 1, 32), ('x', 1, 1, 32),
                     ('rk4', 1, 0, 64), ('euler', 1, 1, 13), ('verlet', float('nan'), 2, 32)]:
            with self.assertRaises(ValueError):
                clock.integrate(*args)
