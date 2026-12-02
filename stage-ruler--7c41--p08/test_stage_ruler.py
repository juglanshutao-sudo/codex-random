import copy
import csv
import io
import math
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import stage_ruler as sr

ROOT = Path(__file__).resolve().parent


class StageRulerTests(unittest.TestCase):
    def setUp(self):
        self.marks = sr.read_csv(ROOT / "examples/marks.csv", sr.MARK)
        self.segments = sr.read_csv(ROOT / "examples/segments.csv", sr.LINE)
        self.ledger = sr.calibrate(self.marks)

    def test_reference_distance_and_uncertainty(self):
        a, b = sr.measure(self.ledger, self.segments)["results"]
        self.assertAlmostEqual(a["length_um"], 49.98135732804786, places=10)
        self.assertAlmostEqual(a["u_fit_um"], 0.04218386971204692, places=10)
        self.assertEqual((b["dx_um"], b["dy_um"], b["length_um"], b["u_fit_um"]), (3, 4, 5, 0))
        bfit = self.ledger["profiles"][b["config"]]["x"]
        self.assertEqual((bfit["slope_px_per_um"], bfit["um_per_px"]), (-4, 0.25))

    def test_oracle_when_installed(self):
        try:
            from scipy.stats import linregress
        except ImportError:
            self.skipTest("optional SciPy unavailable")
        for config, profile in self.ledger["profiles"].items():
            for axis, fit in profile.items():
                marks = [r for r in self.marks if r["config"] == config and r["axis"] == axis]
                q = [int(r["index"]) * float(r["pitch"]) * sr.UNITS[r["unit"]] for r in marks]
                oracle = linregress(q, [float(r["px"]) for r in marks])
                self.assertAlmostEqual(fit["slope_px_per_um"], oracle.slope, places=12)
                self.assertAlmostEqual(fit["intercept_px"], oracle.intercept, places=12)
                self.assertAlmostEqual(fit["slope_se_px_per_um"], oracle.stderr, places=10)
                self.assertAlmostEqual(fit["u_um_per_px"], oracle.stderr / oracle.slope**2, places=10)

    def test_two_marks_in_active_direction(self):
        marks = [r for r in self.marks if r["axis"] == "x" or int(r["index"]) < 2]
        ledger = sr.calibrate(marks)
        diag = sr.measure(ledger, self.segments)["results"][0]
        self.assertEqual((diag["u_status"], diag["u_fit_um"]), ("insufficient-dof", None))
        self.segments[0]["y2"] = self.segments[0]["y1"]
        flat = sr.measure(ledger, self.segments)["results"][0]
        self.assertEqual(flat["u_status"], "fit-only")
        self.assertGreater(flat["u_fit_um"], 0)
        self.segments[0]["x2"] = self.segments[0]["x1"]
        zero = sr.measure(ledger, self.segments)["results"][0]
        self.assertEqual((zero["length_um"], zero["u_status"], zero["u_fit_um"]), (0, "zero-length", None))

    def test_malformed_marks(self):
        for faulty in [{"index": "1"}, {"px": "nan"}, {"px": "-inf"}, {"index": "1.5"},
                       {"unit": "s"}, {"pitch": "0"}, {"pitch": "10.1"}, {"config": ""},
                       {"axis": "z"}, {"px": "33.1"}]:
            with self.subTest(faulty=faulty), self.assertRaises(ValueError):
                sr.calibrate([{**self.marks[0], **faulty}, *self.marks[1:]])
        for invalid in [[], self.marks[:1], self.marks[:5]]:
            with self.assertRaises(ValueError):
                sr.calibrate(invalid)
        with self.assertRaisesRegex(ValueError, "too small"):
            sr.axis_fit([(0, 10, 30), (1, 10, math.nextafter(30.0, math.inf))])

    def test_configuration_and_endpoint_errors(self):
        for rows in [[{**self.segments[0], "config": "unknown"}], [self.segments[0]] * 2,
                     [{**self.segments[0], "x1": "nan"}], [{**self.segments[0], "x2": ""}]]:
            with self.assertRaises(ValueError):
                sr.measure(self.ledger, rows)

    def test_inputs_replayed_and_integrity_checked(self):
        report = sr.measure(self.ledger, self.segments)
        sr.replay(report)
        for where in ["results", "segments", "calibration_sha256", "calibration"]:
            altered = copy.deepcopy(report)
            if where == "results":
                altered[where][0]["length_um"] = 0
            elif where == "segments":
                altered[where][0]["x2"] = "180"
            elif where == "calibration":
                altered[where]["profiles"][self.segments[0]["config"]]["x"]["um_per_px"] = 5
            else:
                altered[where] = "old"
            with self.assertRaisesRegex(ValueError, "disagrees"):
                sr.export_csv(altered)

    def test_real_cli_and_output_integrity(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            folder = Path(folder)
            ledger, report, table = [folder / name for name in ("ledger.json", "report.json", "out.csv")]
            mark = ROOT / "examples/marks.csv"
            seg = ROOT / "examples/segments.csv"
            for args in [["calibrate", mark, "-o", ledger], ["measure", ledger, seg, "-o", report],
                         ["export", report, "-o", table], ["replay", report]]:
                self.assertEqual(sr.main(list(map(str, args))), 0)
            with table.open() as stream:
                records = list(csv.DictReader(stream))
            self.assertEqual(len(records), 2)
            self.assertEqual(float(records[1]["length_um"]), 5.0)
            original = report.read_bytes()
            self.assertEqual(sr.main(["export", str(report), "-o", str(report)]), 2)
            self.assertEqual(report.read_bytes(), original)
            bad = folder / "bad.csv"
            bad.write_text("config,axis,index,pitch,unit,px,px\na,x,0,10,um,1,1\n")
            self.assertEqual(sr.main(["calibrate", str(bad), "-o", str(report)]), 2)
            self.assertEqual(report.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
