"""Review regressions: definitions, exact clocks, and the JSON wire format."""
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path

from mirror import summarize
from study import estimates


class MedianTests(unittest.TestCase):
    def test_fair_baseline_on_fully_observed_c(self):
        result = estimates([(101, 0), (101, 100)])
        self.assertEqual(result["observed"], 50)
        self.assertEqual(result["observed_lower"], result["oracle"])
        self.assertEqual(result["observed_lower"], 0)

    def test_integer_and_half_integer_on_wide_clock(self):
        a = 9007199254740993
        for b in (a, a+1, 10**400):
            sample = [(a, "C"), (b, "C")]
            result = summarize(sample)
            self.assertEqual(result["observed_median_midpoint"], F(a+b, 2))
            self.assertEqual(result["observed_lower"], a)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "input.csv"
                path.write_text(f"time,status\n{a},C\n{b},C\n")
                output = subprocess.check_output(
                    [sys.executable, "-B", "mirror.py", "analyze", str(path), "--json"], text=True)
                data = json.loads(output, parse_float=Decimal)
                self.assertEqual(F(data["observed_median_midpoint"]), F(a+b, 2))
