import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from clock_orchard import ANCHORS, CONDITIONS, QUERIES, experiment, fit, simulate


class ClockTests(unittest.TestCase):
    def test_known_algebra_and_duplicate_timestamp(self):
        for method in ("ols", "ts"):
            line = fit([(3, 9), (0, 3), (3, 9), (5, 13)], method)
            self.assertAlmostEqual(line.predict(10), 23)
            self.assertAlmostEqual(line.slope, 2)

    def test_center_outlier_separates_estimators(self):
        points = [(x, 2*x + 3 + (25 if x == 2 else 0)) for x in range(5)]
        self.assertAlmostEqual(fit(points, "ols").predict(10), 28)
        self.assertAlmostEqual(fit(points, "ts").predict(10), 23)

    def test_uniform_delay_indistinguishable_from_offset(self):
        for method in ("ols", "ts"):
            self.assertAlmostEqual(fit([(0, 0.05), (1, 1.05), (2, 2.05)], method).predict(0), .05)

    def test_no_leverage_and_invalid_number(self):
        for points in ([], [(0, 1)], [(3, 1), (3, 2)], [(0, 0), (1, float("nan"))]):
            with self.assertRaises(ValueError):
                fit(points, "ts")

    def test_paired_conditions(self):
        cases = dict(simulate(6))
        self.assertTrue(set(ANCHORS).isdisjoint(QUERIES))
        for case, count in CONDITIONS.items():
            self.assertEqual(sum(r[2] for r in cases[case]), count)
            for (_, clean, _), (_, observed, delayed) in zip(cases["clean"], cases[case]):
                self.assertAlmostEqual(observed - clean, .050 if delayed else 0)
        sparse_ids = {a for a, _, d in cases["sparse"] if d}
        self.assertLess(sparse_ids, {a for a, _, d in cases["majority"] if d})

    def test_saved_evidence_round_trip(self):
        with TemporaryDirectory() as folder:
            out = Path(folder) / "run"
            experiment(out)
            summary = json.loads((out / "summary.json").read_text())
            with gzip.open(out / "anchors.csv.gz", "rt", newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 7680)
            with (out / "queries.csv").open(newline="") as file:
                queries = list(csv.DictReader(file))
            with (out / "trials.csv").open(newline="") as file:
                trials = list(csv.DictReader(file))
            self.assertEqual((len(queries), len(trials)), (40, 384))
            self.assertEqual(sum(summary["hypotheses"].values()), 3)
            for trial in trials:
                slope = float(trial["slope"])
                offset = float(trial["b_at_zero_s"])
                errors = [abs(slope*float(q["a_s"]) + offset - float(q["true_b_s"])) for q in queries]
                self.assertAlmostEqual(float(trial["mae_ms"]), 1000*sum(errors)/len(errors))
            with self.assertRaises(ValueError):
                experiment(out)


if __name__ == "__main__":
    unittest.main()
