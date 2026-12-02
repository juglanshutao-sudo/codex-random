import csv
import io
import itertools
import json
import math
import statistics
import tempfile
import unittest
from pathlib import Path

from orchard import components, model, theoretical_ratio
from study import MASTER, paired_rows, percentile, replay, run

MAIN = Path(__file__).parent / "evidence" / "main"


class StudyTests(unittest.TestCase):
    def test_exact_two_strata_by_enumeration(self):
        # Integrate the squared error over ALL permutations and jitters by
        # two-point Gaussian quadrature on the four independent jitter axes.
        nodes = [0.5 - .5 / math.sqrt(3), 0.5 + .5 / math.sqrt(3)]
        for share in (0, 0.5, 1):
            errors = []
            for px, py in itertools.product(itertools.permutations(range(2)), repeat=2):
                for u, v, w, t in itertools.product(nodes, repeat=4):
                    x = ((px[0] + u)/2, (py[0] + v)/2)
                    y = ((px[1] + w)/2, (py[1] + t)/2)
                    errors.append((model(components(x), share) + model(components(y), share))/2 - 2)
            self.assertAlmostEqual(statistics.mean(errors), 0, places=13)
            self.assertAlmostEqual(statistics.mean(x*x for x in errors) / .5,
                                   theoretical_ratio(2, share), places=13)

    def test_quantile_and_replay(self):
        self.assertEqual(percentile([1, 5, 7], 0.25), 3)
        for share, rows in paired_rows(MASTER, 8, 4, 2).items():
            buffer = io.StringIO()
            replay(buffer, MASTER, 8, 4, share, 1)
            points = list(csv.DictReader(io.StringIO(buffer.getvalue())))
            for method in ("iid", "lhs"):
                outputs = [float(p["f"]) for p in points if p["method"] == method]
                self.assertEqual(len(outputs), rows[1][method + "_calls"])
                self.assertEqual(statistics.mean(outputs), rows[1][method + "_est"])

    def test_small_run_and_output_protection(self):
        with tempfile.TemporaryDirectory() as here:
            dest = Path(here) / "sample"
            summary = run(dest, 77, [4], [7], 16, 39)
            self.assertEqual(len(summary), 3)
            self.assertEqual(json.loads((dest / "manifest.json").read_text())["rows"], 48)
            with self.assertRaisesRegex(ValueError, "already exists"):
                run(dest, 77, [4], [7], 16, 39)
            bad = Path(here) / "bad"
            with self.assertRaises(ValueError):
                run(bad, 77, [3], [7], 16, 39)
            self.assertFalse(bad.exists())

    def test_archived_panel_reconciliation(self):
        with (MAIN / "summary.csv").open() as f:
            results = list(csv.DictReader(f))
        expected = set(itertools.product((2, 8), (4, 16, 64), (0, .5, 1)))
        observed = set()
        for res in results:
            d, n, share = int(res["d"]), int(res["n"]), float(res["share"])
            observed.add((d, n, share))
            name = f"d{d}-n{n}-s{int(share*100):03d}.csv"
            with (MAIN / "raw" / name).open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([int(r["replicate"]) for r in rows], list(range(1024)))
            for method in ("iid", "lhs"):
                errors = [float(r[method + "_est"]) - 2 for r in rows]
                self.assertEqual({int(r[method + "_calls"]) for r in rows}, {n})
                self.assertEqual(errors, [float(r[method + "_error"]) for r in rows])
                self.assertEqual([e*e for e in errors], [float(r[method + "_sqerr"]) for r in rows])
                self.assertEqual(statistics.variance(errors), float(res[method + "_var"]))
                self.assertAlmostEqual(math.sqrt(statistics.mean(e*e for e in errors)),
                                       float(res[method + "_rmse"]), places=13)
            delta = [float(r["lhs_sqerr"]) - float(r["iid_sqerr"]) for r in rows]
            self.assertEqual(delta, [float(r["lhs_minus_iid_sqerr"]) for r in rows])
            self.assertAlmostEqual(statistics.mean(delta), float(res["mean_paired_delta_sqerr"]))
            self.assertAlmostEqual(float(res["lhs_var"])/float(res["iid_var"]), float(res["ratio"]))
            self.assertLess(abs(float(res["iid_var"])*n - 1), .20)
            self.assertLess(abs(float(res["ratio"])/float(res["theory_ratio"]) - 1), .30)
        self.assertEqual(len(results), 18)
        self.assertEqual(observed, expected)


if __name__ == "__main__":
    unittest.main()
