import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from obst import parse_input, solve
from research import exhaustive

HERE = Path(__file__).resolve().parent


class TreeTests(unittest.TestCase):
    def test_exhaustive_oracle(self):
        import csv
        counts = exhaustive(csv.writer(io.StringIO()))
        self.assertEqual(counts, [2, 8, 32, 128, 512])

    def test_two_cost_conventions(self):
        r = solve(dict(keys=list("abcde"), p=[15, 10, 5, 10, 20], q=[5, 10, 5, 5, 5, 10]))
        self.assertEqual((r["weighted_comparisons"], r["dummy_visit_cost"], r["mean"]), (235, 275, "47/20"))

    def test_empty_and_zero(self):
        for weight, mean in [(0, None), (8, "0")]:
            r = solve(dict(keys=[], p=[], q=[weight]))
            self.assertEqual((r["tree"]["root"], r["mean"], r["weighted_comparisons"]), ("gap:0", mean, 0))
        zeros = solve(dict(keys=[0, 1, 2], p=[0]*3, q=[0]*4))
        self.assertEqual(zeros["roots_by_start"], [[0, 0, 0], [1, 1], [2]])
        self.assertIsNone(zeros["mean"])

    def test_large_exact_integers(self):
        w = 10**100
        r = solve(dict(keys=["雪"], p=[w], q=[w, w]), "knuth")
        self.assertEqual((r["weighted_comparisons"], r["mean"]), (3*w, "1"))

    def test_validation(self):
        base = dict(keys=[1, 2], p=[1, 2], q=[0, 0, 0])
        for update in (dict(keys=[2, 1]), dict(keys=[1,1]), dict(keys=[1,"2"]),
                       dict(keys=[True,2]), dict(q=[0]), dict(p=[1]),
                       dict(p=[1, -1]), dict(q=[False,1,1]), dict(q=[1.0,0,1]),
                       dict(keys="ab"), dict(extra=True)):
            with self.subTest(update=update), self.assertRaises(ValueError):
                parse_input(dict(base, **update))

    def test_cli(self):
        cmd = [sys.executable, "-B", str(HERE / "obst.py")]
        data = (HERE / "examples/left-gap.json").read_text()
        for method in ("both", "knuth", "full"):
            run = subprocess.run(cmd + ["-", "--method", method], input=data, text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), solve(json.loads(data), method))
        for inp in ("{", "null", (HERE / "examples/invalid.json").read_text()):
            run = subprocess.run(cmd + ["-"], input=inp, text=True, capture_output=True)
            self.assertEqual((run.returncode, run.stdout), (2, ""))
            self.assertIn("输入错误", run.stderr)


if __name__ == "__main__":
    unittest.main()
