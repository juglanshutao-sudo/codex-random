import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from logstride import LogError, export, measure

ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples/intake.las"
UPSTREAM = ROOT / "examples/lasio-wrapped.las"


class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def custom(self, text):
        path = self.folder / "case.las"
        path.write_text(text)
        return measure(path)

    def test_declared_null_and_interval_break(self):
        report = measure(EXAMPLE)
        self.assertEqual((report["samples"], report["null_readings"]), (8, 6))
        g1, g2, c1, c2 = report["intervals"]
        self.assertEqual((g1["start_depth"], g1["end_depth"], g1["samples"]), ("100.5", "101", 2))
        self.assertEqual(g2["start_depth"], "102")
        self.assertEqual(c2["curve_unit"], "IN")
        self.assertEqual(report["issues"][0]["skipped_steps"], 1)

    def test_reordered_grid_distinguishes_local_jump_from_absent_depth(self):
        header = EXAMPLE.read_text().split("~A")[0].replace("STOP.FT 104", "STOP.FT 101.5")
        r = self.custom(header + "~A\n100 1 2\n101 3 4\n100.5 5 6\n101.5 7 8\n")
        self.assertEqual([i["code"] for i in r["issues"]], ["depth_gap", "reversed_depth", "depth_gap"])
        self.assertEqual(r["grid_coverage"], {"available": True, "expected": 4,
                         "observed": 4, "absent": 0, "absent_ranges": []})
        self.assertEqual(measure(EXAMPLE)["grid_coverage"]["absent_ranges"],
                         [{"start_depth": "101.5", "end_depth": "101.5", "samples": 1}])
        self.assertEqual(measure(UPSTREAM)["grid_coverage"]["absent_ranges"],
                         [{"start_depth": "909.75", "end_depth": "909.5", "samples": 3}])

    def test_joint_windows_and_export(self):
        selected = measure(EXAMPLE, [2, 3])
        self.assertEqual([(r["start_depth"], r["end_depth"], r["span"], r["samples"])
                          for r in selected["usable_windows"]], [("103", "104", "1", 3)])
        out = self.folder / "window-ticket"
        export(selected, out)
        with (out / "usable.csv").open(newline="") as fp:
            row, = csv.DictReader(fp)
        self.assertEqual((row["first_line"], row["last_line"]), ("19", "21"))
        with self.assertRaisesRegex(LogError, "distinct"):
            measure(EXAMPLE, [2, 2])
        with self.assertRaisesRegex(LogError, "measurement columns"):
            measure(EXAMPLE, [1])

    def test_joint_window_breaks_at_missing_depth(self):
        path = self.folder / "gap.las"
        header = EXAMPLE.read_text().split("~A")[0]
        path.write_text(header + "~A\n100 1 2\n100.5 1 2\n102 1 2\n")
        self.assertEqual([w["samples"] for w in measure(path, [2, 3])["usable_windows"]], [2, 1])

    def test_real_wrapped_file(self):
        r = measure(UPSTREAM)
        self.assertEqual((r["samples"], r["first_depth"], r["last_depth"]), (2, "910", "909.875"))
        self.assertEqual([i["mnemonic"] for i in r["intervals"]], ["DT", "EATT", "TPL", "FFI"])
        self.assertEqual((r["intervals"][3]["first_value_line"], r["intervals"][3]["last_value_line"]), (63, 69))
        self.assertEqual(r["issues"][0]["code"], "stop_mismatch")

    def test_reverse_duplicate_fractional_and_start(self):
        r = self.custom(EXAMPLE.read_text().replace("100 31", "100.25 31").replace("102 -123", "101 -123")
                        .replace("102.5 30", "100.5 30"))
        self.assertEqual([i["code"] for i in r["issues"]],
                         ["start_mismatch", "off_step", "duplicate_depth", "reversed_depth", "depth_gap"])

    def test_variable_grid(self):
        r = self.custom(EXAMPLE.read_text().replace("STEP.FT 0.5", "STEP.FT 0"))
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["intervals"][0]["samples"], 3)

    def test_repeated_curve_name_survives(self):
        r = self.custom(EXAMPLE.read_text().replace("CAL.IN", "GR.IN"))
        self.assertEqual([c["column"] for c in r["curves"] if c["mnemonic"] == "GR"], [2, 3])

    def test_structural_failures(self):
        text = EXAMPLE.read_text()
        cases = [(text.replace("STEP.FT", "STEP.M"), "differs"),
                 (text.replace("NULL. -123.4500 :", "OTHER. -123.4500 :"), "missing NULL"),
                 (text.replace("100 31", "-123.45 31"), "NULL index"),
                 (text.replace("103.5 33", "103.5 nan"), "invalid numeric"),
                 (text.replace("103.5 33 8.3", "103.5 33"), "expected 3"),
                 (text.replace("VERS. 2.0", "VERS. 1.2"), "LAS 2.0"),
                 (UPSTREAM.read_text().rsplit("\n", 2)[0], "incomplete wrapped")]
        for content, message in cases:
            with self.subTest(message), self.assertRaisesRegex(LogError, message):
                self.custom(content)

    def test_export_reopen_and_no_replace(self):
        r = measure(UPSTREAM)
        out = self.folder / "ticket"
        export(r, out)
        self.assertEqual(json.loads((out / "report.json").read_text()), r)
        for name, count in (("missing.csv", 4), ("diagnostics.csv", 1)):
            with (out / name).open(newline="") as fp:
                self.assertEqual(len(list(csv.DictReader(fp))), count)
        with self.assertRaisesRegex(LogError, "exists"):
            export(r, out)

    def test_cli_exit_codes(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "logstride.py"), *args],
                                  capture_output=True, text=True)
        self.assertEqual(run(EXAMPLE).returncode, 0)
        self.assertEqual(run(EXAMPLE, "--fail-on-findings").returncode, 1)
        self.assertEqual(run(self.folder / "absent.las").returncode, 2)


if __name__ == "__main__":
    unittest.main()
