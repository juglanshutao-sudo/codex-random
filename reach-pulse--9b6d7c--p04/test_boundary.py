import unittest
from boundary import probe


class DecimalBoundary(unittest.TestCase):
    def test_text_endpoints_and_both_sides(self):
        for row in probe():
            with self.subTest(row=row):
                self.assertEqual(row["predicted"], row["positive_for_every_event"])
                if row["predicted"]:
                    self.assertIsNone(row["first_negative_step"])
                    self.assertIsNone(row["first_strict_negative_step"])
                    self.assertEqual(row["minimum_m3_s"], 0)
                else:
                    self.assertIn(row["first_strict_negative_step"], (1, 3))
                    cutoff = row["negative_reporting_threshold_m3_s"]
                    self.assertEqual(row["first_negative_step"] is not None,
                                     row["minimum_m3_s"] < -cutoff)
