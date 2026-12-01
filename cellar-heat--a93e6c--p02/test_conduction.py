import cmath
import math
import unittest

from conduction import Wall, errors, exact, finite_volume, frequency, lag_hours, one_capacity
from study import acceptable, assess, evaluate


def shoot_in_space(w, omega, steps=300):
    """Independent RK4 integration from the interior, using inward flux there = 1."""
    dx = w.thickness / steps
    t, q = w.inside_film, 1 + 0j
    def slope(u, v):
        return v / w.conductivity, 1j * omega * w.capacity * u
    for _ in range(steps):
        a, b = slope(t, q)
        c, d = slope(t + dx * a / 2, q + dx * b / 2)
        e, f = slope(t + dx * c / 2, q + dx * d / 2)
        g, h = slope(t + dx * e, q + dx * f)
        t += dx * (a + 2 * c + 2 * e + g) / 6
        q += dx * (b + 2 * d + 2 * f + h) / 6
    return 1 / (t + w.outside_film * q)


class ConductionTests(unittest.TestCase):
    def test_series_resistance(self):
        for films in ((0, 0), (.04, .13), (0, .13), (.04, 0)):
            w = Wall(outside_film=films[0], inside_film=films[1])
            dc = 1 / (sum(films) + .18 / .72)
            self.assertAlmostEqual(exact(w, 0).real, dc)
            self.assertAlmostEqual(one_capacity(w, 0).real, dc)
            self.assertLess(abs(finite_volume(w, 0, 128).indoor_flux - dc), 1e-10)
            self.assertLess(abs(exact(w, 1e-14) - dc), 1e-8)

    def test_surface_closed_form(self):
        om = frequency(6)
        w = Wall(outside_film=0, inside_film=0)
        z = w.thickness * cmath.sqrt(1j * om * w.capacity / w.conductivity)
        self.assertAlmostEqual(exact(w, om), z / (w.resistance * cmath.sinh(z)))

    def test_independent_shooting_for_robin_boundaries(self):
        for p in (6, 24, 168):
            for films in ((0, 0), (.04, .13), (0, .13)):
                w = Wall(thickness=.36, outside_film=films[0], inside_film=films[1])
                om = frequency(p)
                self.assertLess(abs(exact(w, om) / shoot_in_space(w, om) - 1), 1e-7)

    def test_one_cell_is_2r1c(self):
        w = Wall()
        self.assertLess(abs(one_capacity(w, frequency(24)) - finite_volume(w, frequency(24), 1).indoor_flux), 1e-14)

    def test_period_crossing(self):
        hour = lambda h: cmath.exp(-2j * math.pi * h / 24)
        self.assertAlmostEqual(lag_hours(hour(-.1), 24), 23.9)
        self.assertAlmostEqual(errors(hour(.2), hour(-.1), 24)["lag_error_h"], .3)

    def test_full_matrix_and_split(self):
        rows = list(evaluate())
        _, ok = assess(rows)
        self.assertTrue(ok)
        decisions = [acceptable(r) for r in rows if r["method"] == "2R1C"]
        self.assertTrue(any(decisions))
        self.assertFalse(all(decisions))
        # Matched amplitude alone would call this short-period case acceptable.
        row = next(r for r in rows if (r["method"], r["boundary"], r["thickness_m"], r["period_h"])
                   == ("2R1C", "air-film", .18, 6))
        self.assertLess(abs(row["amplitude_error_pct"]), 10)
        self.assertFalse(acceptable(row))

    def test_invalid_inputs(self):
        for value in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                frequency(value)
            with self.assertRaises(ValueError):
                Wall(thickness=value)
        with self.assertRaises(ValueError):
            Wall(outside_film=-1)
        with self.assertRaises(ValueError):
            finite_volume(Wall(), frequency(24), 0)


if __name__ == "__main__":
    unittest.main()
