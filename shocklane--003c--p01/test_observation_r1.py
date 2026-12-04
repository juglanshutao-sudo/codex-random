"""R1-only regressions for mixed cells, lookahead and time-stamped mass."""
from fractions import Fraction as F
import unittest

from observation_exact import averages, sensor_index
from observe_r1 import integrate, integral, read_at


class ObservationTests(unittest.TestCase):
    def test_translated_jump_and_grid_dependent_detector(self):
        # At t=1/4 the east-going shock is at +1/16 inside the right cell.
        self.assertEqual(averages(2, F(1,8), F(1,2), F(-1,32), F(1,4)),
                         [1/8, 61/128])
        for n, expected in [(96, 37/64), (192, 11/32)]:
            field = averages(n, F(3,16), F(13,16), F(1,128), F(1,4))
            self.assertEqual(field[sensor_index(n, F(1,128))], expected)
        self.assertEqual(sensor_index(96, F(1,16)), 51)  # exactly on a face

    def test_two_requests_one_macrostep_have_distinct_release_and_update_counts(self):
        # In tick units dt=1/96000. A 26-tick separation should not use two
        # different pairs of uniform-grid states or count a future update for hold.
        requests = [3281, 3307]
        base = tuple(range(0, 4001, 1000))
        split = tuple(sorted((*base, *requests)))
        init = averages(96, F(1,8), F(1,2), F(-7,128), 0)
        for scheme in ("godunov", "classical_lf", "fixed_rusanov"):
            regular = integrate(init, base, 96000, 1/8, 1/2, scheme)
            interrupted = integrate(init, split, 96000, 1/8, 1/2, scheme)
            for j, t in enumerate(requests):
                hold = read_at(regular, t, "hold")
                linear = read_at(regular, t, "linear")
                exact_time = read_at(interrupted, t, "split")
                self.assertEqual(hold[2:], (3000, 4000, 3000, t, 3))
                self.assertEqual(linear[2:], (3000, 4000, t, 4000, 4))
                self.assertEqual(exact_time[2:], (t, t, t, t, 4+j))
                # f(left)-f(right) is negative, so the stale held mass is larger.
                target = averages(96, F(1,8), F(1,2), F(-7,128), F(t,96000))
                expected_gap = (t - 3000) / 96000 * (1/4 - 7/64)
                self.assertAlmostEqual(integral(hold[0], 2/96) - integral(target, 2/96),
                                       expected_gap, places=13)
                self.assertAlmostEqual(integral(linear[0], 2/96), integral(target, 2/96), places=13)
                self.assertAlmostEqual(integral(exact_time[0], 2/96), integral(target, 2/96), places=13)

if __name__ == "__main__":
    unittest.main()
