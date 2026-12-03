import csv
import io
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core import boundary_pairs, estimate, profile, shifted
from laglab import LAGS, pct, structure_score, summarize

BASE = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(BASE / "laglab.py"), *map(str, args)],
                          text=True, capture_output=True)


class Mechanics(unittest.TestCase):
    def test_easy_values(self):
        self.assertEqual(estimate([1, 1, 1, 1], 2), (0, 0))
        m, c = estimate([0, 1, 5], 1)
        self.assertEqual(m, 4.25)
        self.assertAlmostEqual(c, 3.5389723865, places=5)
        self.assertEqual(estimate([0, 1, 5], 2)[0], 12.5)

    def test_invariances(self):
        values = [1, -2, 5, 0, -7]
        for h in range(1, 5):
            ref = estimate(values, h)
            self.assertEqual(estimate([v + 3 for v in values], h), ref)
            for v, w in zip(estimate([-2 * x for x in values], h), ref):
                self.assertAlmostEqual(v, 4 * w)

    def test_pair_membership(self):
        for h in range(1, 13):
            for start, width, count in [(0, 1, 1), (128, 1, 2), (126, 5, 2 * min(h, 5))]:
                pairs = boundary_pairs(256, h, start, width)
                shifted_zeros = shifted([0] * 256, start, width, 15)
                oracle = [(i, i+h) for i in range(256-h) if shifted_zeros[i] != shifted_zeros[i+h]]
                self.assertEqual(pairs, oracle)
                self.assertEqual(len(pairs), count)

    def test_resampling_and_rng(self):
        self.assertEqual(pct([2, 6], .25), 3)
        summary = summarize([(1, .25), (10, 2.5), (5, 1.25)], 200, 6)
        self.assertEqual((summary["ci025"], summary["ci975"]), (.75, .75))
        self.assertEqual(profile(10, .8, 2), profile(10, .8, 2))
        self.assertNotEqual(profile(10, .8, 2), profile(10, .8, 3))

    def test_offset_roundoff(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.csv"
            def query(values, *args):
                path.write_text("value\n" + "".join(f"{v}\n" for v in values))
                result = cli("inspect", path, "--start", "0", "--lag", "1", *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                return list(csv.DictReader(io.StringIO(result.stdout)))
            row = query([0, 1, 2, 3], "--width", "4", "--shift", "1e17")[0]
            self.assertEqual(row["altered_m"], row["clean_m"])
            self.assertEqual(row["altered_ch"], row["clean_ch"])
            self.assertEqual(row["changed_pairs"], "0")
            values = [10**16, 10**16 + 2, 10**16 + 4]
            row = query(values, "--shift", "1", "--pairs-at", "1")[0]
            self.assertEqual((row["altered_difference_j_minus_i"], row["changed_in_float"]), ("1.0", "1"))
            row = query([0, 1e16], "--shift", "0.25")[0]
            self.assertEqual((row["boundary_pairs"], row["changed_pairs"]), ("1", "0"))
            row = query([0, 1e16], "--shift", "0.25", "--pairs-at", "1")[0]
            self.assertEqual(row["changed_in_float"], "0")

    def test_structure_target(self):
        truth = [1 - .8**h + 225 / (256 - h) for h in LAGS]
        curves = [[(t, t + 1)] for t in truth]
        targets, scores = structure_score(curves, 128, 1, 15)
        self.assertEqual(targets, truth)
        self.assertAlmostEqual(scores[0][0], 0)
        self.assertAlmostEqual(scores[0][1], 1)
        clean, _ = structure_score(curves, 0, 256, 15)
        self.assertEqual(clean, [1 - .8**h for h in LAGS])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            result = cli("experiment", "--out", target, "--reps", "4", "--bootstrap", "10")
            self.assertEqual(result.returncode, 0, result.stderr)
            with (target / "profiles.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 24)
            args = ("inspect", target / "example.csv", "--lag", "2", "--start", "0")
            row = next(csv.DictReader(io.StringIO(cli(*args).stdout)))
            self.assertEqual((row["pairs"], row["changed_pairs"]), ("255", "1"))
            pair = next(csv.DictReader(io.StringIO(cli(*args, "--pairs-at", "2").stdout)))
            self.assertEqual((pair["i"], pair["j"]), ("0", "2"))
            self.assertEqual(cli(*args, "--width", "300").returncode, 2)
            (target / "bad.csv").write_text("value\n1\nnan\n", encoding="utf8")
            self.assertIn("第 3 行", cli("inspect", target / "bad.csv").stderr)


if __name__ == "__main__":
    unittest.main()
