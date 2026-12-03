import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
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

    def test_terminal_retains_sub_float_precision(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"in.csv", Path(tmp)/"out.csv"
            src.write_text("time_h,in_m3_s\n0,0\n1.2,1\n2.4,0\n")
            cmd = [sys.executable, "-B", "pulse.py", str(src), "--k", "3.00000000000000000001",
                   "--x", ".2", "--out", str(dst)]
            result = json.loads(subprocess.check_output(cmd, text=True))
            self.assertFalse(result["positive_for_every_event"])
            self.assertEqual(result["first_strict_negative_step"], 1)
            self.assertIsNone(result["first_negative_step"])
            self.assertEqual(result["k_h_fraction"],
                             "300000000000000000001/100000000000000000000")
