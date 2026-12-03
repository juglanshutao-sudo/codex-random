"""Integration and adversarial replay checks, all standard library."""
import copy
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from math import lcm
from pathlib import Path

from ledger import merge_images, solve
from records import load
from replay import verify

ROOT = Path(__file__).resolve().parent


def request(a, b, rows, holdouts=()):
    def pack(rows):
        return [dict(modulus=m, residue=r) for m, r in rows]
    return dict(max_num=a, max_den=b, images=pack(rows), holdouts=pack(holdouts))


class LedgerTest(unittest.TestCase):
    def result(self, data, status, reason=None):
        book = solve(data)
        self.assertEqual(verify(data, book), status)
        if reason is not None:
            self.assertEqual(book["reason"], reason)
        return book

    def test_demo_and_failures(self):
        for name, status, why in [
            ("negative", "certified", "unique_in_bounds"),
            ("insufficient", "insufficient", "modulus_threshold"),
            ("overlap-conflict", "inconsistent", "crt_conflict"),
            ("corrupt-holdout", "inconsistent", "holdout_failure"),
            ("nonunit-holdout", "inconsistent", "holdout_failure"),
            ("no-bounded-fraction", "inconsistent", "no_bounded_fraction"),
        ]:
            with self.subTest(name=name):
                book = self.result(load(ROOT / "examples" / (name + ".json")), status, why)
                if status != "certified":
                    self.assertIsNone(book["fraction"])

    def test_effective_information(self):
        data = request(3, 1, [(4, 3), (6, -1), (6, 5)])
        book = self.result(data, "certified")
        self.assertEqual([r["modulus"] for r in book["crt"]], [4, 12, 12])
        self.assertEqual(book["fraction"], [-1, 1])
        self.assertEqual(book["holdout_checks"], [])

    def test_crt_oracle(self):
        # Canonical representative by complete scan over the lcm period.
        for m, n in itertools.product(range(2, 11), repeat=2):
            M = lcm(m, n)
            for r, s in itertools.product(range(m), range(n)):
                values = [x for x in range(M) if x % m == r and x % n == s]
                _, x, mod, ok = merge_images(request(1, 1, [(m,r),(n,s)])["images"])
                self.assertEqual((x, mod) if ok else None, (values[0], M) if values else None)

    def test_threshold_and_holdout_isolation(self):
        for m in (7, 8, 9):
            data = request(2, 2, [(m, 1)], [(101,1)])
            self.result(data, "certified" if m > 8 else "insufficient")
        self.assertEqual(self.result(request(0, 3, [(12,0)]), "certified")["fraction"], [0, 1])
        self.result(request(0, 3, [(12,4)]), "inconsistent")
        for n in (-5,5):
            self.assertEqual(self.result(request(5,3,[(31, n*pow(3,-1,31))]), "certified")["fraction"], [n,3])

    def test_large_and_sage_fixture(self):
        m = 10**120 + 7
        n, d = -(10**40 + 1), 101
        self.assertEqual(self.result(request(abs(n),d,[(m,n*pow(d,-1,m))]), "certified")["fraction"], [n,d])
        self.assertEqual(self.result(request(119,53,[(100000,11323)]), "certified")["fraction"], [119,53])

    def test_input_contract(self):
        for data in (request(1, 1, []), request(True, 1, [(5, 1)]), request(1, 0, [(5, 1)]),
                     request(1, 1, [(3, 1.0)]), request(1, 1, [(1, 0)]),
                     request(1, 1, [(10, 0)], [(6, 0)]), request(1, 1, [(5, 1)], [(6, 1),(9, 1)])):
            with self.assertRaises(ValueError):
                solve(data)

    def test_transcript_tamper(self):
        data = load(ROOT / "examples/negative.json")
        original = solve(data)
        for path, value in [
            (("crt",0,"x"), 6), (("crt",1,"lift"), 99), (("strict_threshold",), 1),
            (("euclid",0,0), 0), (("euclid",), []), (("holdout_checks",), []),
            (("holdout_checks",0,"predicted"), 8), (("fraction",0), 37),
            (("probe","denominator_in_bounds"), 1), (("status",), "insufficient"),
            (("request","images",0,"residue"), 100), (("crt",), {}),
        ]:
            book = copy.deepcopy(original)
            obj = book
            for field in path[:-1]:
                obj = obj[field]
            obj[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                verify(data, book)

    def test_cli_reopen_and_failure(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT/"residue.py"), *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/"out.json"
            for name, code in (("negative",0), ("nonunit-holdout",3)):
                source = ROOT/"examples"/(name+".json")
                self.assertEqual(run("solve", source, "-o", target).returncode, code)
                self.assertEqual(run("verify", source, target).returncode, 0)
                self.assertIn("Holdouts checked", run("show", source, target).stdout)
            original = target.read_bytes()
            self.assertEqual(run("solve", target, "-o", target).returncode, 2)
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(run("verify", ROOT/"examples/negative.json", target).returncode, 2)
            target.write_text('{"max_num":1,"max_num":0}')
            self.assertIn("duplicate JSON", run("solve", target).stderr)


if __name__ == "__main__":
    unittest.main()
