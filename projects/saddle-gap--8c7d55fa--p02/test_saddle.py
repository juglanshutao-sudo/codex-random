import csv
import io
import math
import unittest

from diagnostics import full_cycle, predicted_motion_step, quadrature_period
from physics import crossing_fraction, measure, period, represented_gap, rk4
from saddle import CHARTS, EXPONENTS, DENOMINATORS, observations, sweep, write_csv


class SaddleTests(unittest.TestCase):
    def test_agm_independent_integral_entire_grid(self):
        for gap in [10.0**-j for j in EXPONENTS] + [math.pi-1e-5]:
            self.assertAlmostEqual(period(gap) / quadrature_period(gap), 1, places=13)

    def test_limit_small_oscillations(self):
        self.assertAlmostEqual(period(math.pi-1e-5) / math.tau, 1, places=10)

    def test_equilibrium_and_invalid_inputs(self):
        self.assertEqual(period(0.0), math.inf)
        for gap, step, horizon in [(0, 0.01, 1), (math.pi, 0.01, 1),
                                   (1, math.nan, 1), (1, 0, 1), (1, 1e-10, 1),
                                   (math.nan, .01, 1), (0.1, .01, 0)]:
            with self.assertRaises(ValueError):
                measure(gap, step, 'gap', horizon)

    def test_exact_linear_and_cubic_event(self):
        self.assertEqual(crossing_fraction(-1, 0, 1, 1), 1)
        # y=s^3+s-(p^3+p) has its unique upward root at p.
        for p in (.01, .33, .98):
            offset = p**3 + p
            self.assertAlmostEqual(crossing_fraction(-offset, 2-offset, 1, 4), p)

    def test_chart_equivalence_one_step(self):
        theta, vel, h = 1.31, -0.6, 0.0625
        x, v = rk4(theta, vel, h, -1)
        u, w = rk4(math.pi-theta, -vel, h, 1)
        self.assertAlmostEqual(math.pi-u, x, places=14)
        self.assertAlmostEqual(-w, v, places=14)

    def test_direction_and_symmetry_full_return(self):
        for gap in (0.1, 0.5, 1.0):
            h = 1/256
            quarter = measure(gap, h, "angle").hermite
            self.assertLess(abs(full_cycle(gap,h)/quarter-1), 1e-10)

    def test_quartic_step_refinement_in_centered_chart(self):
        errors = [abs(measure(0.1, 1/n, "gap").hermite - period(0.1)) for n in (16,32,64)]
        for larger, smaller in zip(errors, errors[1:]):
            self.assertTrue(14 < larger/smaller < 18)

    def test_timeout_and_csv_roundtrip(self):
        rows = list(observations(1e-14, 1/256, 1/1024))
        self.assertTrue(all(r['steps'] == 0 and r['status'] == 'horizon_reached' for r in rows))
        output = io.StringIO()
        write_csv(rows, output)
        decoded = list(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(len(decoded), 6)
        self.assertTrue(all(r['estimated_period']=='' and r['first_motion_step']=='' for r in decoded))

    def test_release_quantization_and_control(self):
        g = 1e-16
        self.assertEqual(math.pi-g, math.pi)
        self.assertAlmostEqual(represented_gap(math.pi)/1.2246467991473532e-16, 1)
        a = measure(g, .125, "angle")
        matched = measure(g, .125, "gap_matched")
        self.assertEqual(a.release, matched.release)
        self.assertNotEqual(a.release, g)
        self.assertEqual(a.first_motion_step,predicted_motion_step(a.initial_position,.125))

    def test_grid_coverage_event_brackets_and_error_budget(self):
        rows = list(sweep())
        cells = {(r['gap_rad'], r['step'], r['chart'], r['event']) for r in rows}
        expected = len(EXPONENTS)*len(DENOMINATORS)*len(CHARTS)*2
        self.assertEqual(len(cells),expected)
        self.assertEqual(len(rows),expected)
        for r in rows:
            self.assertEqual(r['force_calls'],4*r['steps'])
            if r['status']=='crossed':
                self.assertTrue(0 <= r['event_bias'] <= 4*r['step'])
                error = r['estimated_period'] - r['target_period']
                reconstructed = r['input_bias'] + r['march_and_hermite_bias'] + r['event_bias']
                self.assertAlmostEqual(error, reconstructed, places=12)
            else:
                self.assertIsNone(r['estimated_period'])


if __name__ == '__main__':
    unittest.main()
