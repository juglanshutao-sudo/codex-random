import math
import unittest

import numpy as np
from scipy.integrate import solve_ivp

import clock


class PhaseTests(unittest.TestCase):
    def test_same_energy_and_different_exact_crossings(self):
        for amplitude in (0.3, 2.5, 3.12):
            p = clock.period(amplitude)
            start_q, start_momentum = 0, 2 * math.sin(amplitude / 2)
            self.assertAlmostEqual(clock.energy(start_q, start_momentum), clock.energy(amplitude, 0))
            def descending(t, state):
                return state[0]
            descending.direction = -1
            ref = solve_ivp(lambda t, z: [z[1], -math.sin(z[0])], (0, 0.8*p),
                            (start_q, start_momentum), events=descending, method='DOP853',
                            rtol=1e-13, atol=1e-14, max_step=p/100)
            self.assertAlmostEqual(ref.t_events[0][0] / p, 0.5, places=9)
            for method in clock.METHODS:
                bottom = clock.integrate(method, amplitude, 1, 256, release="bottom")
                turning = clock.integrate(method, amplitude, 1, 256)
                self.assertEqual(bottom.calls, turning.calls)
                self.assertEqual(bottom.p[0], start_momentum)
                self.assertEqual(bottom.q[0], 0)
                np.testing.assert_array_equal(bottom.t, turning.t)

    def test_bottom_rejects_launch_rounded_onto_separatrix(self):
        with self.assertRaisesRegex(ValueError, "separatrix"):
            clock.integrate("rk4", math.nextafter(math.pi, 0), 2, 64, release="bottom")

    def test_pair_timing_uses_both_phase_offsets(self):
        from phase_study import compare_pair
        runs, events, pair = compare_pair(0.3, 8, 512, 'rk4')
        self.assertEqual([row['release'] for row in runs], ['turning', 'bottom'])
        self.assertEqual(pair['paired_ordinal'], 8)
        for release, offset in [('turning', 0.25), ('bottom', 0.5)]:
            records = [r for r in events if r['release'] == release]
            self.assertAlmostEqual(records[0]['exact_time'] / clock.period(0.3), offset)
            last = records[pair['paired_ordinal'] - 1]
            self.assertAlmostEqual(pair[f'{release}_phase_error_cycles'],
                                   (last['time'] - last['exact_time']) / clock.period(0.3))
            self.assertLess(abs(pair[f'{release}_phase_error_cycles']), 1e-5)

    def test_observed_escape_disables_paired_libration_timing(self):
        from phase_study import compare_pair
        runs, _, pair = compare_pair(3.12, 8, 256, 'verlet')
        turning, bottom = runs
        self.assertFalse(turning['crossed_barrier'])
        self.assertTrue(bottom['crossed_barrier'])
        self.assertGreater(bottom['max_abs_angle'], math.pi)
        self.assertLess(bottom['first_escape_time'], bottom['exact_period'] / 2)
        self.assertEqual(pair['escaped'], 'bottom')
        self.assertIsNone(pair['paired_ordinal'])
        self.assertIsNone(pair['turning_phase_error_cycles'])
        self.assertIsNone(pair['bottom_phase_error_cycles'])
