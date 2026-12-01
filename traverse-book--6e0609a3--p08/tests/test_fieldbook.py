import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class FieldbookCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.report = self.work / "report"

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, str(ROOT / "traverse.py"), *map(str, args)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def run_example(self, name, code=0):
        return self.cli("adjust", EXAMPLES / f"{name}-control.json",
                        EXAMPLES / f"{name}.csv", "--out", self.report, code=code)

    def run_custom(self, body, control=None, code=0, out=None):
        if control is None:
            control = json.loads((EXAMPLES / "loop-control.json").read_text())
        ctrl_path = self.work / "control.json"
        obs_path = self.work / "observations.csv"
        ctrl_path.write_text(json.dumps(control))
        obs_path.write_text("from,to,azimuth,distance\n" + body)
        return self.cli("adjust", ctrl_path, obs_path, "--out", out or self.report, code=code)

    def summary(self):
        return json.loads((self.report / "summary.json").read_text())

    def rows(self):
        with (self.report / "legs.csv").open(newline="") as data:
            return list(csv.DictReader(data))

    def test_willis_published_adjusted_coordinates(self):
        self.run_example("willis")
        self.cli("verify", self.report)
        report = self.summary()
        self.assertEqual(report["raw_quality"], "PASS")
        self.assertAlmostEqual(float(report["ratio_denominator"]), 9400, delta=20)
        self.assertAlmostEqual(float(report["raw_misclosure"]["east"]), -0.0205, delta=0.00005)
        self.assertAlmostEqual(float(report["raw_misclosure"]["north"]), -0.0027, delta=0.00005)
        # Printed adjusted coordinates in UNSW Ch 4 Example 3, rounded to 1 mm.
        stations = [(336571.121, 6245405.591), (336547.124, 6245368.384),
                    (336547.541, 6245280.759)]
        for row, (east, north) in zip(self.rows(), stations, strict=True):
            self.assertAlmostEqual(float(row["adjusted_E"]), east, delta=0.0005)
            self.assertAlmostEqual(float(row["adjusted_N"]), north, delta=0.0005)
        self.assertEqual(report["adjusted_end"], report["target"])

    def test_fail_remains_after_adjustment_with_exact_oracle(self):
        self.run_example("loop", code=1)
        report = self.summary()
        self.assertEqual(report["raw_quality"], "FAIL")
        self.assertEqual(report["adjusted_end"], report["target"])
        self.assertEqual(report["total_length"], "319")
        self.assertEqual(report["ratio_denominator"], "319")
        self.assertEqual(report["raw_misclosure"], {"east": "1", "north": "0"})
        for row, length in zip(self.rows(), (100, 60, 99, 60), strict=True):
            self.assertLess(abs(Fraction(row["correction_E"]) + Fraction(length, 319)),
                            Fraction(1, 10**16))
            self.assertEqual(row["correction_N"], "0")
        self.assertIn("FAIL", self.cli("verify", self.report).stdout)

    def test_exact_oblique_reciprocals(self):
        control = {"mode": "loop", "unit": "ft", "start": {"station": "A", "east": 5, "north": -4},
                   "min_ratio": 100000}
        self.run_custom('A,"peg, west",33.25,45.5\n"peg, west",A,213.25,45.5\n', control)
        report = self.summary()
        self.assertTrue(report["zero_misclosure"])
        self.assertIsNone(report["ratio_denominator"])
        self.assertEqual(report["unit"], "ft")
        self.assertEqual(report["raw_end"], report["start"])
        self.assertEqual(self.rows()[0]["to"], "peg, west")
        self.cli("verify", self.report)

    def test_equality_at_cutoff(self):
        data = json.loads((EXAMPLES / "loop-control.json").read_text())
        data["min_ratio"] = 319
        self.run_custom("P1,P2,90,100\nP2,P3,0,60\nP3,P4,270,99\nP4,P1,180,60\n", data)
        self.assertEqual(self.summary()["raw_quality"], "PASS")

    def test_traverse_validation(self):
        bad = [
            ("P1,P2,90,1\nZ,P1,270,1\n", "断开"),
            ("P1,P2,90,1\nP2,P1,0,1\nP1,P1,0,1\n", "重复测站"),
            ("P1,P2,90,1\nP2,P3,180,1\n", "控制终点"),
            ("P1,P1,90,1\n", "重复测站"),
            ("P1,P2,360,1\n", "[0°"),
            ("P1,P2,30:60:00,1\n", "小于 60"),
            ("P1,P2,30:00:60,1\n", "小于 60"),
            ("P1,P2,12:5,1\n", "度分秒"),
            ("P1,P2,90,0\n", "大于 0"),
            ("P1,P2,90,-0.5\n", "大于 0"),
            ("P1,P2,90,NaN\n", "有限"),
            ("P1,,90,1\n", "站名"),
            ("P1,P2,90,1,extra\n", "字段数"),
            ("", "无观测"),
        ]
        for body, message in bad:
            with self.subTest(body=body):
                result = self.run_custom(body, code=2)
                self.assertIn(message, result.stderr)
                self.assertFalse(self.report.exists())

    def test_control_validation(self):
        base = json.loads((EXAMPLES / "loop-control.json").read_text())
        for override, expected in (({"min_ratio": 0}, "大于 0"), ({"unit": "km"}, "unit"),
                                   ({"mode": "link"}, "字段"), ({"end": base["start"]}, "字段")):
            with self.subTest(override=override):
                self.assertIn(expected, self.run_custom("P1,P2,90,100\n",
                              {**base, **override}, code=2).stderr)

    def test_summary_type_changes_are_detected(self):
        self.run_example("willis")
        original = self.summary()
        for field, val in [("zero_misclosure", 0), ("leg_count", 3.0)]:
            (self.report / "summary.json").write_text(json.dumps({**original, field: val}))
            self.assertIn("summary.json", self.cli("verify", self.report, code=2).stderr)

    def test_revision_comparison(self):
        revised = self.work / "corrected.csv"
        revised.write_text((EXAMPLES / "loop.csv").read_text().replace(",99", ",100"))
        result = self.cli("compare", EXAMPLES / "loop-control.json", EXAMPLES / "loop.csv", revised)
        diff = json.loads(result.stdout)
        self.assertEqual(diff["before"]["raw_quality"], "FAIL")
        self.assertEqual(diff["after"]["raw_quality"], "PASS")
        self.assertEqual(diff["after"]["linear_misclosure"], "0")
        self.assertEqual([r["to"] for r in diff["stations"] if r["changed_observation"]], ["P4"])
        self.assertEqual(diff["stations"][-1]["adjusted_shift"], {"east": "0", "north": "0"})

    def test_existing_output_preserved(self):
        self.report.mkdir()
        (self.report / "marker").write_text("keep")
        self.assertIn("已存在", self.run_example("willis", code=2).stderr)
        self.assertEqual(list(self.report.iterdir()), [self.report / "marker"])

    def test_readback_detects_changed_cell_then_summary(self):
        self.run_example("willis")
        table_path = self.report / "legs.csv"
        original = table_path.read_text()
        rows = list(csv.reader(io.StringIO(original)))
        rows[2][rows[0].index("correction_N")] = "0"
        with table_path.open("w", newline="") as dest:
            csv.writer(dest).writerows(rows)
        error = self.cli("verify", self.report, code=2)
        self.assertIn("第 3 行 correction_N", error.stderr)
        table_path.write_text(original)
        summary = self.summary()
        summary["raw_quality"] = "FAIL"
        (self.report / "summary.json").write_text(json.dumps(summary))
        self.assertIn("summary.json", self.cli("verify", self.report, code=2).stderr)


if __name__ == "__main__":
    unittest.main()
