"""Independent numeric guards for each single-effect sweep and the annual table."""
from datetime import date
import unittest
from seasonal import control_rows, match_table, crossing_table
from sundial import days_between


class Controls(unittest.TestCase):
    def test_four_way_controls(self):
        rows = list(control_rows())
        self.assertEqual(len(rows), 366)
        for key, expected in [("eccentricity_only_min", 7.66), ("tilt_only_min", 9.865)]:
            self.assertAlmostEqual(max(r[key] for r in rows), expected, delta=.01)
            self.assertAlmostEqual(min(r[key] for r in rows), -expected, delta=.01)
        feb = rows[44]
        self.assertEqual(feb["date"], "2024-02-14")
        self.assertAlmostEqual(feb["eccentricity_only_min"], -5.071203, places=5)
        self.assertAlmostEqual(feb["tilt_only_min"], -9.247722, places=5)
        self.assertLess(max(abs(r["both_zero_min"]) for r in rows), 1e-9)

    def test_daily_ephemeris_and_transitions(self):
        rows = match_table("daily")
        self.assertEqual([r["date"] for r in rows], [d.isoformat() for d in
                         days_between(date(2023,1,1), date(2023,12,31))])
        events = crossing_table(rows)
        self.assertEqual(len(events), 4)
        self.assertEqual([r["jpl_bracket_noon_utc"][5:7] for r in events], ["04","06","09","12"])

if __name__ == "__main__":
    unittest.main()
