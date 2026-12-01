from datetime import date
from math import pi, sin
import unittest
from sundial import ECC, ROOT, days_between, eccentric_anomaly, evaluate, harmonic, reference_rows, solar_model


class SolarTests(unittest.TestCase):
    def test_noon_anchor(self):
        self.assertAlmostEqual(harmonic(date(2000, 1, 1)), 229.18*(.000075+.001868-.014615))

    def test_inverse_kepler(self):
        for e in (0, ECC, .4, .8):
            for mean in (-pi, -1.2, -.001, 0, .4, 2.8, pi):
                a = eccentric_anomaly(mean, e)
                self.assertAlmostEqual(a-e*sin(a), mean, places=12)

    def test_circular_equatorial_control(self):
        for day in days_between(date(2024, 1, 1), date(2024, 12, 31)):
            self.assertLess(abs(solar_model(day, 0, 0)), 1e-9)

    def test_earth_branch_crossing_and_seasons(self):
        march = [solar_model(d) for d in days_between(date(2024, 3, 14), date(2024, 3, 25))]
        self.assertLess(max(abs(x-y) for x,y in zip(march,march[1:])), .4)
        self.assertLess(solar_model(date(2024, 2, 14)), -13)
        self.assertGreater(solar_model(date(2024, 11, 3)), 16)

    def test_ephemeris_anchor(self):
        rows = list(reference_rows(ROOT / "data/horizons-monthly.txt"))
        self.assertEqual(len(rows), 13)
        self.assertAlmostEqual(rows[0][1], -0.055266930*3600-.00855, places=9)

    def test_parameter_controls_and_calendar(self):
        with self.assertRaises(ValueError):
            evaluate(date(2024, 2, 29), float("nan"))
        self.assertEqual(evaluate(date(2024, 2, 29))["date"], "2024-02-29")
        with self.assertRaises(ValueError):
            evaluate(date(2200, 1, 1))

if __name__ == "__main__":
    unittest.main()
