import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from inventory import InputError, POINT_FIELDS, TREE_FIELDS, estimate


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)


class InventoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.p, self.t = self.work / "points.csv", self.work / "trees.csv"

    def calc(self, rows, points=(("A", 10),), policy="half"):
        write_csv(self.p, POINT_FIELDS, points)
        write_csv(self.t, TREE_FIELDS, rows)
        return estimate(self.p, self.t, policy)

    def test_published_eight_point_aggregate_empty_point_mutation(self):
        with (BASE / "examples/alabama_counts.csv").open() as file:
            ref = list(csv.DictReader(file))
        points = [(r["point"], r["baf_ft2_ac"]) for r in ref]
        # Published counts only. Use a synthetic stem per tally to exercise V1.
        rows = [(r["point"], j, "fixture", 12, "prism-in", "", "")
                for r in ref for j in range(1, int(r["tally"]) + 1)]
        report = self.calc(rows, points)
        self.assertEqual([p["weighted_tally"] for p in report["points"]], [10, 9, 9, 7, 11, 8, 9, 9])
        self.assertEqual(report["stand"]["ba_ft2_ac"], 90)
        extra = self.calc(rows, points + [("9", 10)])
        self.assertEqual(extra["stand"]["ba_ft2_ac"], 80)
        self.assertEqual(extra["points"][:-1], report["points"])

    def test_dbh_distance_and_near_tie(self):
        def one(d, x):
            return self.calc([("A", "1", "oak", d, "horizontal", x, "")])["trees"][0]

        self.assertEqual(one(10, 28)["decision"], "out")
        bigger = one(12, 28)
        self.assertEqual((bigger["decision"], bigger["limit_ft"]), ("in", 33))
        self.assertLess(bigger["full_expansion_tpa"], one(10, 28)["full_expansion_tpa"])
        self.assertEqual(one(12, "33.000000000001")["decision"], "out")
        self.assertEqual(one(12, "32.999999999999")["decision"], "in")
        self.assertEqual(one(12, 33)["decision"], "boundary")

    def test_slope_and_policy(self):
        for sign in [-1, 1]:
            for policy, weight in (("in", 1), ("half", 0.5), ("out", 0)):
                t = self.calc([("A", 1, "oak", 10, "slope", 34.375, sign * 75)],
                              policy=policy)["trees"][0]
                self.assertEqual(t["horizontal_ft"], 27.5)
                self.assertEqual((t["decision"], t["weight"]), ("boundary", weight))
                self.assertEqual(t["point_ba_ft2_ac"], weight * 10)
                self.assertAlmostEqual(t["point_tpa"], weight * 10 / (math.pi * (10 / 24) ** 2))

    def test_real_five_stem_card(self):
        report = estimate(BASE / "examples/clemson_points.csv", BASE / "examples/clemson_trees.csv", "half")
        self.assertEqual(report["stand"]["ba_ft2_ac"], 50)
        self.assertEqual(round(report["stand"]["tpa"], 1), 102.9)
        factors = [t["full_expansion_tpa"] for t in report["trees"]]
        for observed, printed in zip(factors, [27.94, 16.02, 38.51, 10.37, 10.06]):
            self.assertAlmostEqual(observed, printed, delta=.01)

    def test_usfs_expansion_examples(self):
        points = [(str(n), 10) for n in range(1, 6)]
        rows = [("1", 1, "x", 11.5, "prism-in", "", ""), ("1", 2, "y", 5.2, "prism-in", "", "")]
        result = self.calc(rows, points)
        for t, expected in zip(result["trees"], (2.773, 13.562)):
            self.assertAlmostEqual(t["stand_tpa"], expected, delta=.002)

    def test_reconcile_species_points_and_trees(self):
        report = estimate(BASE / "examples/points.csv", BASE / "examples/trees.csv", "half")
        self.assertEqual(report["stand"]["no_records_points"], 1)
        for metric, contribution in (("tpa", "stand_tpa"), ("ba_ft2_ac", "stand_ba_ft2_ac")):
            target = report["stand"][metric]
            self.assertAlmostEqual(target, sum(x[metric] for x in report["species"]))
            self.assertAlmostEqual(target, sum(x[metric] for x in report["points"]) / 3)
            self.assertAlmostEqual(target, sum(t[contribution] for t in report["trees"]))

    def test_all_empty_and_all_out(self):
        report = self.calc([])
        self.assertEqual(report["stand"]["tpa"], 0)
        self.assertEqual(report["stand"]["zero_tally_points"], 1)
        report = self.calc([("A", 1, "oak", 6, "prism-out", "", "")])
        self.assertEqual(report["stand"]["zero_tally_points"], 1)
        self.assertEqual(report["stand"]["no_records_points"], 0)

    def test_invalid_field_cards(self):
        good = ("A", 1, "oak", 10, "horizontal", 20, "")
        invalid = [
            ([good], []), ([good], [("A", 0)]), ([good, good], [("A", 10)]),
            ([good], [("X", 10)]), ([good], [("A", 10), ("A", 20)]),
        ]
        for index, value in [(1, ""), (2, ""), (3, "0"), (3, "NaN"), (3, "1e3"),
                             (4, "horizontal_m"), (4, "slope"), (4, "prism-out"),
                             (5, "-1"), (5, ""), (6, "30")]:
            bad = list(good)
            bad[index] = value
            invalid.append(([bad], [("A", 10)]))
        for rows, points in invalid:
            with self.subTest(rows=rows, points=points), self.assertRaises(InputError):
                self.calc(rows, points)

    def test_cli_reopen_and_failed_import_preserves_output(self):
        self.calc([("A", "01", "oak", 10, "horizontal", 28, "")])
        output = self.work / "report.json"
        def command(*args):
            return subprocess.run([sys.executable, "-B", str(BASE / "tally.py"), *args],
                                  capture_output=True, text=True)
        args = ("run", self.p, self.t, "--boundary", "half", "--output")
        self.assertEqual(command(*args, output).returncode, 0)
        previous = output.read_bytes()
        self.assertTrue(json.loads(previous)["sources"]["trees"]["sha256"])
        self.assertIn("Decision out", command("trace", output, "A", "01").stdout)
        self.assertEqual(command("trace", output, "A", "unknown").returncode, 2)
        self.assertEqual(command(*args, self.p).returncode, 2)
        self.t.write_text("point,tree,dbh_cm\n", encoding="utf-8")
        bad = command(*args, output)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("header", bad.stderr)
        self.assertEqual(output.read_bytes(), previous)
        self.assertFalse(list(self.work.glob(".prism-*")))


if __name__ == "__main__":
    unittest.main()
