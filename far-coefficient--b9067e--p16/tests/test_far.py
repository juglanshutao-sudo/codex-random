import io
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from far import lookup, parse_case


ROOT = Path(__file__).resolve().parents[1]


def direct(initial, coefficients, modulus, index):
    values = list(initial)
    while len(values) <= index:
        values.append(sum(v * values[-lag] for lag, v in enumerate(coefficients, 1)) % modulus)
    return values[index] % modulus


class Calculations(unittest.TestCase):
    def test_random_against_direct(self):
        rng = random.Random(1602)
        for _ in range(750):
            d = rng.randint(1, 9)
            m = rng.choice([2, 7, 8, 15, 16, 27, 1001])
            a, c = ([rng.randint(-20, 20) for _ in range(d)] for _ in range(2))
            n = rng.randrange(150)
            self.assertEqual(lookup(a, c, m, n)["value"], direct(a, c, m, n), (a, c, m, n))

    def test_tail_zeros(self):
        for a, c in (([7, 1, 5], [2, 0, 0]), ([0, 4, 9, -3], [0, 0, 0, 0])):
            for n in range(60):
                self.assertEqual(lookup(a, c, 8, n)["value"], direct(a, c, 8, n))

    def test_coin_count(self):
        with (ROOT / "examples/coin-ways.json").open() as source:
            a, c, m, n = parse_case(source)
        t = n // 10
        self.assertEqual(lookup(a, c, m, n)["value"], (5 * t * t + 4 * t + 1) % m)
        for n in range(100):
            ways = sum((n - 5 * j) // 2 + 1 for j in range(n // 5 + 1))
            self.assertEqual(lookup(a, c, m, n)["value"], ways % m)

    def test_hundred_digits_and_constant(self):
        n = int("1234567890" * 10)
        for a, c, m in ((-19, -17, 64), (5, 1, 8), (4, 0, 2)):
            r = lookup([a], [c], m, n, True)
            self.assertEqual(r["value"], a * pow(c, n, m) % m)
            self.assertEqual(len(r["trace"]), n.bit_length())

    def test_trace_and_index_zero(self):
        zero = lookup([2, 5], [3, 1], 8, 0, True)
        self.assertEqual((zero["value"], zero["trace"], zero["verification"]["weights"]), (2, [], [1, 0]))
        data = lookup([2, 5, -1, 3], [3, -2, 0, 4], 8, 5, True)
        self.assertEqual(data["value"], 7)
        for n, row in zip([5, 2, 1], data["trace"], strict=True):
            self.assertEqual(row["index"], str(n))
            self.assertEqual(row["bit"], n % 2)
            self.assertEqual(row["denominator_product"][1::2], [0] * 4)
            self.assertEqual(row["p"], row["numerator_product"][n % 2::2])
            self.assertEqual(row["q"], row["denominator_product"][::2])
            self.assertEqual(row["q"][0], 1)

    def test_invalid_fields(self):
        base = dict(initial=[7], coefficients=[1], modulus=8, index=0)
        for key, value in (("initial", []), ("initial", [7, 4]), ("coefficients", [True]),
                           ("coefficients", [1.0]), ("index", "-2"), ("index", "٣"),
                           ("index", -1), ("modulus", 1), ("modulus", True), ("typo", 42)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                parse_case(io.StringIO(json.dumps({**base, key: value})))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_case(io.StringIO('{"index":0,"index":2}'))


class EntryPoint(unittest.TestCase):
    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, "-B", "far.py", *args], input=stdin,
                              text=True, cwd=ROOT, capture_output=True)

    def test_file_stdin_failure_recovery(self):
        bad = self.cli("-", stdin='{"index":')
        self.assertEqual(bad.returncode, 2)
        self.assertIn("input error", bad.stderr)
        self.assertEqual(bad.stdout, "")
        self.assertEqual(self.cli("absent-case.json").returncode, 2)
        good = self.cli("-", "--index", "25", "--json", stdin=(ROOT / "examples/coin-ways.json").read_text())
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout)["value"], 42)

    def test_index_beyond_python_default_string_limit(self):
        n = "1" + "0" * 4400
        r = self.cli("-", "--json", stdin=json.dumps(dict(initial=[3], coefficients=[-1], modulus=8, index=n)))
        self.assertEqual(r.returncode, 0, r.stderr)
        obj = json.loads(r.stdout)
        self.assertEqual((obj["value"], obj["index"]), (3, n))


if __name__ == "__main__":
    unittest.main()
