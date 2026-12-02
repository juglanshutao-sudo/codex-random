from itertools import permutations
from math import gcd, lcm
from pathlib import Path
import json
import random
import subprocess
import sys
import unittest

from almanac import read_book
from cycles import Alignment, Conflict, Rule, combine


HERE = Path(__file__).resolve().parent


def cli(*args, data=None):
    return subprocess.run([sys.executable, "-B", str(HERE / "almanac.py"), *args],
                          cwd=HERE, input=data, capture_output=True, text=True)


class ArithmeticTests(unittest.TestCase):
    def test_known_reference_examples(self):
        for specs, expected in [
                ([(2, 3), (3, 5), (2, 7)], (23, 105)),
                ([(6, 10), (0, 4)], (16, 20)),
                ([(2, 3), (5, 6)], (5, 6))]:
            for order in permutations(specs):
                result = combine([Rule(str(i), a, m) for i, (a, m) in enumerate(order)])
                self.assertEqual(result, Alignment(*expected))

    def test_random_against_two_independent_invariants(self):
        rng = random.Random(7316)
        for i in range(1200):
            seed = rng.randint(-2000, 2000)
            mods = [rng.randint(1, 13) for _ in range(rng.randint(0, 7))]
            rules = [Rule(str(j), seed + rng.randint(-5, 5)*m if i % 2
                          else rng.randint(-2000, 2000), m) for j, m in enumerate(mods)]
            period = lcm(*mods)
            result = combine(rules)
            lo = rng.randint(-210, 12)
            hi = lo + rng.randint(0, 250)
            hits = [d for d in range(lo, hi+1) if all((d-r.phase) % r.period == 0 for r in rules)]
            if isinstance(result, Conflict):
                self.assertFalse(hits)
                self.assertIn(result.left, rules)
                self.assertIn(result.right, rules)
                g = gcd(result.left.period, result.right.period)
                self.assertEqual(result.divisor, g)
                self.assertNotEqual((result.left.phase-result.right.phase) % g, 0)
                continue
            self.assertTrue(0 <= result.phase < period and result.period == period)
            self.assertTrue(all((result.phase-r.phase) % r.period == 0 for r in rules))
            expected = len(hits), hits[0] if hits else None, hits[-1] if hits else None
            self.assertEqual(result.window(lo, hi), expected)

    def test_powers_and_period_one(self):
        anchor = 10**180 + 8
        mods = [2**120, 3**90, 6**51, 1, 2**120]
        p = lcm(*mods)
        value = combine([Rule(str(i), anchor-m, m) for i, m in enumerate(mods)])
        self.assertEqual(value, Alignment(anchor % p, p))
        self.assertEqual(value.window(anchor-17*p, anchor+42*p), (60, anchor-17*p, anchor+42*p))


class WorkflowTests(unittest.TestCase):
    def test_frozen_native_workflows(self):
        for book, args, evidence in [
                ("calendar-round", ["--from", "1900-01-01", "--to", "2120-01-01"], "calendar-round.txt"),
                ("workshop", ["--from", "-50", "--to", "50", "--offset", "2", "--limit", "2", "--json"], "workshop.json"),
                ("conflict", ["--from", "-40", "--to", "40", "--json"], "conflict-v2.json"),
                ("workshop", ["--from", str(-10**40), "--to", str(10**40), "--limit", "0", "--json"], "big-window.json")]:
            with self.subTest(book=book, evidence=evidence):
                process = cli(f"examples/{book}.json", *args)
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertEqual(process.stdout, (HERE/"evidence"/evidence).read_text(encoding="utf-8"))

    def test_outside_window_and_last_page(self):
        for lo, hi, offset, count, first, last, expected in [
                (0, 9, 0, "0", None, None, []),
                (-8, -8, 0, "1", "-8", "-8", ["-8"]),
                (-8, 10, 2, "2", "-8", "10", []),
                (-8, 10, 1, "2", "-8", "10", ["10"])]:
            proc = cli("examples/workshop.json", "--from", str(lo), "--to", str(hi),
                       "--offset", str(offset), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual((out["status"], out["count"]), ("aligned", count))
            self.assertEqual(out["first"] and out["first"]["day"], first)
            self.assertEqual(out["last"] and out["last"]["day"], last)
            self.assertEqual([hit["day"] for hit in out["hits"]], expected)

    def test_empty_conjunction_with_thousands_of_digits(self):
        huge = "1" + "0"*5100
        proc = cli("-", "--from", "0", "--to", huge, "--offset", huge, "--limit", "1",
                   "--json", data='{"rules":[]}')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["count"], huge[:-1]+"1")
        self.assertEqual(out["hits"], [{"day": huge}])

    def test_input_errors(self):
        base = {"name": "钟", "at": 0, "every": 2}
        for raw in ['{"rules": [],"rules": []}', '[]', '{"rules":{}}',
                    json.dumps({"rules": [base, base]}),
                    json.dumps({"rules":[dict(base, unknown=8)]}),
                    json.dumps({"rules":[dict(base, at="2022-02-29")], "epoch":"2024-01-01"}),
                    json.dumps({"rules":[dict(base, every=True)]}),
                    json.dumps({"rules":[dict(base, every=0)]}),
                    json.dumps({"rules":[dict(base, at="2024-01-01")]}),
                    json.dumps({"rules":[dict(base, name="x\ny")]})]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                read_book(raw)
        for bounds in [("--from","2","--to","1"), ("--from","x","--to","1"),
                       ("--from","0","--to","1","--limit","1001")]:
            p = cli("examples/workshop.json", *bounds)
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)
            self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
