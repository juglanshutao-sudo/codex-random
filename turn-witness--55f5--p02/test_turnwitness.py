import json
import math
import subprocess
import sys
import unittest

from experiment import corpus, decode, oracle
from turnwitness import orient


class OrientTests(unittest.TestCase):
    def test_directions(self):
        a, b, c = (0, 0), (1, 0), (0, 1)
        self.assertEqual(orient(a, b, c), (1, "filter"))
        self.assertEqual(orient(a, c, b).sign, -1)
        self.assertEqual(orient(a, a, b).sign, 0)

    def test_lost_unit(self):
        n = 2**27
        a, b, c = (0, 0), (n, n+1), (n+1, n+2)
        self.assertEqual(orient(a, b, c), (-1, "exact-cancellation"))
        self.assertEqual(orient(a, b, c, method="plain").sign, 0)

    def test_subnormal_and_overflow(self):
        for size in (math.ulp(0.0), sys.float_info.max):
            self.assertEqual(orient((0, 0), (size, 0), (0, size)).sign, 1)
        h = sys.float_info.max
        self.assertEqual(orient((-h, -h), (h, h), (h, -h)).sign, -1)
        self.assertIsNone(orient((-h, -h), (h, h), (h, -h), method="plain").sign)

    def test_conversion_semantics(self):
        self.assertEqual(orient((2**53, 0), (2**53 + 1, 0), (0, 1)).sign, 0)
        self.assertEqual(orient(("0x0p0", "-0.0"), ("0x1p0", 0), (0, 1)).sign, 1)
        for bad in (math.nan, "-inf", "abc", True, 10**400):
            with self.assertRaises(ValueError):
                orient((0, bad), (1, 2), (3, 4))
        with self.assertRaises(ValueError):
            orient((0,), (1, 2), (3, 4))

    def test_oracle_and_differential(self):
        for value in (math.ulp(0.0), -0.0, -0.1, sys.float_info.max):
            self.assertEqual(decode(value), value.as_integer_ratio()[0] * decode(1.0) / value.as_integer_ratio()[1])
        for rows in corpus(92736, 32).values():
            for row in rows:
                a, b, c = row[:2], row[2:4], row[4:]
                expected = oracle(row)
                for method in ("exact", "filtered"):
                    self.assertEqual(orient(a, b, c, method).sign, expected)
                    self.assertEqual(orient(c, b, a, method).sign, -expected)

    def test_reversible_scale_limits(self):
        for size in (math.ulp(0.0), 2.0**-600, 2.0**600, sys.float_info.max):
            row = ((0, 0), (size, 0), (0, size))
            self.assertEqual(orient(*row, "filtered"), (1, "exact-range"))
            self.assertEqual(orient(*row), (1, "scaled-filter"))
        large = 2.0**900
        for span, path in ((394, "scaled-filter"), (395, "scaled-filter"), (396, "exact-range")):
            small = math.ldexp(large, -span)
            self.assertEqual(orient((0, 0), (large, 0), (0, small)), (1, path))

    def test_normalization_can_destroy_a_sign_without_guard(self):
        tiny, big = math.ulp(0.0), 2.0**1023
        row = (0.0, -0.0, big, 0.0, big, tiny)
        self.assertEqual(oracle(row), 1)
        self.assertEqual(oracle(tuple(math.ldexp(x, -1024) for x in row)), 0)
        self.assertEqual(orient(row[:2], row[2:4], row[4:]), (1, "exact-range"))

    def test_overflowed_difference_and_scaled_cancellation(self):
        big = sys.float_info.max
        self.assertEqual(orient((-big, -big), (big, -big), (big, big)), (1, "scaled-filter"))
        n, shift = 2**27, 700
        b = tuple(math.ldexp(x, shift) for x in (n, n+1))
        c = tuple(math.ldexp(x, shift) for x in (n+1, n+2))
        self.assertEqual(orient((0, 0), b, c), (-1, "scaled-exact-cancellation"))

    def test_cli_replays_hex(self):
        args = [sys.executable, "turnwitness.py", "-0x0p0", "0", "0x1p600", "0", "0", "0x1p600"]
        record = json.loads(subprocess.check_output(args))
        self.assertEqual(record["normalized"], {"sign": 1, "path": "scaled-filter"})
        self.assertEqual(record["filtered"]["path"], "exact-range")
        replay = json.loads(subprocess.check_output([*args[:2], *record["binary64_hex"]]))
        self.assertEqual(record, replay)

    def test_invalid_cli(self):
        run = subprocess.run([sys.executable, "turnwitness.py", "0", "0", "1", "0", "0", "NaN"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("finite", run.stderr)


if __name__ == "__main__":
    unittest.main()
