import csv
from decimal import Decimal as D, localcontext
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from sheet_ohms import reduce_csv, solve

ROOT = Path(__file__).resolve().parents[1]


def sample(name="asymmetric"):
    return (ROOT / "examples" / (name + ".csv")).read_text().splitlines()


def reduce(lines, order="ABCD", limit="5"):
    return reduce_csv(io.StringIO("\n".join(lines)), tuple(order), D(limit))


class Solver(unittest.TestCase):
    def test_equal_resistances_and_unit_scaling(self):
        for power in (-460, -2, 0, 11, 460):
            resistance = D(10) ** power
            self.assertAlmostEqual(float(solve(resistance, resistance)/resistance),
                                   math.pi/math.log(2), places=14)

    def test_extreme_contrast_manufactured_probability(self):
        with localcontext() as ctx:
            ctx.prec = 50
            # Rs = pi; exp(-big)=10^-e; -ln(1-10^-e) differs from 10^-e by < 10^-2e.
            for e in (30, 140, 500, 950):
                small, big = D(10) ** -e, e*D(10).ln()
                for pair in ((small, big), (big, small)):
                    self.assertAlmostEqual(float(solve(*pair)), math.pi, places=14)

    def test_nonpositive(self):
        for x in (0, -3, D("NaN"), D("Infinity")):
            with self.assertRaises(ValueError):
                solve(x, 2)

    def test_published_foil_rounded_inputs(self):
        from evidence.foil_comparison import ROWS
        for _, a, b, reported in ROWS:
            self.assertLess(abs(solve(D(a), D(b))/D(reported)-1), D(".002"))


class Reduction(unittest.TestCase):
    def test_reconstructed_sheet_and_offsets(self):
        result = reduce(sample())
        self.assertEqual(result["status"], "ok")
        self.assertAlmostEqual(float(result["sheet_ohm_per_square"]), 100, places=12)
        for config, expected in zip(result["configurations"], (.0002,.0001,.0001,.0002)):
            self.assertAlmostEqual(float(config["pairs"][0]["offset_V"]), expected, places=15)
            self.assertIsNone(config["repeat_spread_pct"])

    def test_all_orientations_of_each_pair(self):
        rows = list(csv.reader(sample()))
        for row in range(1, 5):
            for reverse_i, reverse_v in ((False,True), (True,False), (True,True)):
                changed = [x[:] for x in rows]
                item = changed[row]
                if reverse_i:
                    item[1], item[2] = item[2], item[1]
                    item[5:9] = [str(-D(item[7])), item[8], str(-D(item[5])), item[6]]
                if reverse_v:
                    item[3], item[4] = item[4], item[3]
                    item[6], item[8] = str(-D(item[6])), str(-D(item[8]))
                result = reduce([",".join(r) for r in changed])
                self.assertEqual(result["status"], "ok")
                self.assertAlmostEqual(float(result["sheet_ohm_per_square"]), 100, places=12)

    def test_custom_order_and_perimeter_symmetries(self):
        labels = dict(zip("ABCD", ("pad 2", "蓝", "3", "source")))
        rows = list(csv.reader(sample()))
        for row in rows[1:]:
            row[1:5] = (labels[x] for x in row[1:5])
        for order in ("ABCD", "DCBA", "BCDA"):
            result = reduce([",".join(r) for r in rows], [labels[x] for x in order])
            self.assertAlmostEqual(float(result["sheet_ohm_per_square"]), 100, places=12)

    def test_repeat_weight_equal_per_configuration(self):
        rows = sample("reciprocity-review")
        rows += [rows[1].replace("a1,", "extra,")]
        result = reduce(rows)
        self.assertEqual(result["directions"]["A"]["resistance_ohm"], 11)
        self.assertEqual(result["status"], "review")
        self.assertAlmostEqual(float(result["directions"]["A"]["reciprocity_gap_pct"]), 200/11)

    def test_reversal_and_repeat_warnings_even_when_reciprocal(self):
        report = reduce(sample("repeat-review"))
        self.assertEqual(len(report["flags"]), 2)
        self.assertEqual(report["configurations"][0]["repeat_spread_pct"], 40)
        self.assertEqual(report["configurations"][3]["pairs"][0]["reversal_gap_pct"], 8)
        for item in report["directions"].values():
            self.assertEqual(item["reciprocity_gap_pct"], 0)
        self.assertEqual(reduce(sample("repeat-review"), limit="40")["status"], "ok")

    def test_malformed_input(self):
        rows = sample()
        for index, value in ((0,""), (4,"A"), (2,"A"), (2,"C"), (3,"T"), (5,"0"),
                             (5,"NaN"), (5,"1e251"), (5,"1_000"), (6,"-50"), (7,"1")):
            item = rows[1].split(",")
            item[index] = value
            altered = [rows[0], ",".join(item), *rows[2:]]
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                reduce(altered)
        for bad in ([rows[0]], rows[:-1], rows + [rows[1]], rows + ["too,few"],
                    [rows[0].replace("v_pos_V","v_neg_V"), *rows[1:]]):
            with self.assertRaises(ValueError):
                reduce(bad)
        with self.assertRaises(ValueError):
            reduce(rows, order="ABCC")


class Command(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", "sheet_ohms.py", *args], cwd=ROOT,
                              capture_output=True, text=True)

    def test_json_reopen(self):
        run = self.invoke("examples/asymmetric.csv", "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), json.loads((ROOT/"evidence/asymmetric.json").read_text()))

    def test_exit_codes(self):
        review = self.invoke("examples/reciprocity-review.csv","--json")
        self.assertEqual(review.returncode, 1)
        self.assertEqual(json.loads(review.stdout)["status"], "review")
        for args in (("examples/asymmetric.csv","--limit-pct","-1"), ("missing.csv",)):
            error = self.invoke(*args)
            self.assertEqual(error.returncode, 2)
            self.assertFalse(error.stdout)
            self.assertNotIn("Traceback", error.stderr)


if __name__ == "__main__":
    unittest.main()
