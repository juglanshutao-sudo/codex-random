from contextlib import redirect_stderr, redirect_stdout
import csv
from fractions import Fraction
import io
import math
from pathlib import Path
import tempfile
import unittest

import stage_ruler as sr

ROOT = Path(__file__).resolve().parent


class PrecisionAndBudgetTests(unittest.TestCase):
    def test_old_and_current_offset_behavior(self):
        old = sr.read_json(ROOT / "evidence/v1-offset.json")
        self.assertEqual([r["length_um"] for r in sr.replay(old)["results"]], [.25, 0, 0])
        new = sr.measure(old["calibration"], old["segments"])
        self.assertEqual([r["length_um"] for r in new["results"]], [.25, .25, 0])
        self.assertEqual(new["results"][2]["u_status"], "zero-length")
        self.assertEqual(sr.replay(new), new)

    def test_fractional_offsets_and_unrepresentable_displacements(self):
        self.assertEqual(sr.pixel_delta("123456789012345678901234567890.125",
                                        "123456789012345678901234567890.126"), 0.001)
        with self.assertRaises(ValueError):
            sr.pixel_delta("0", "1e-999")

    def test_mixed_exponents_near_binary_midpoints(self):
        for start in ["-1e-100", "1e-100", "-1e-2500", "1e-2500"]:
            for end in ["9007199254740993", "-9007199254740993"]:
                exact = Fraction(end) - Fraction(start)
                with self.subTest(start=start, end=end):
                    self.assertEqual(sr.pixel_delta(start, end), float(exact))

    def test_displacement_underflow_in_physical_units(self):
        ledger = sr.read_json(ROOT / "evidence/calibration.json")
        row = {"config": "40x-bin2-camB", "image": "test", "segment": "tiny",
               "x1": "0", "x2": "5e-324", "y1": "0", "y2": "0"}
        with self.assertRaisesRegex(ValueError, "physical displacement"):
            sr.measure(ledger, [row])

    def test_migration_and_reference_cli(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            folder = Path(folder)
            cal, report, table = (folder / n for n in ["cal.json", "report.json", "table.csv"])

            def run(*args):
                return sr.main([str(a) for a in args])

            old = ROOT / "evidence/v1-offset.json"
            self.assertEqual(run("export", old, "-o", table), 0)
            with table.open() as stream:
                self.assertEqual([float(r["length_um"]) for r in csv.DictReader(stream)], [.25, 0, 0])
            self.assertEqual(run("remeasure", old, "-o", report), 0)
            self.assertEqual(sr.read_json(report), sr.read_json(ROOT / "evidence/v2-offset.json"))
            self.assertEqual(run("replay", report), 0)
            examples = ROOT / "examples"
            self.assertEqual(run("calibrate", examples / "rm8820-marks.csv", "--references",
                                 examples / "rm8820-reference.csv", "-o", cal), 0)
            self.assertEqual(run("measure", cal, examples / "rm8820-segments.csv", "-o", report), 0)
            self.assertEqual(run("replay", report), 0)
            self.assertEqual(run("export", report, "-o", table), 0)
            self.assertEqual(sr.read_json(report), sr.read_json(ROOT / "evidence/v3-report.json"))
            self.assertEqual(table.read_bytes(), (ROOT / "evidence/v3-measurements.csv").read_bytes())

    def test_shared_pitch_budget(self):
        marks = sr.read_csv(ROOT / "examples/rm8820-marks.csv", sr.MARK)
        segments = sr.read_csv(ROOT / "examples/rm8820-segments.csv", sr.LINE)
        sources = sr.read_csv(ROOT / "examples/rm8820-reference.csv", sr.REFERENCE)
        ledger = sr.calibrate(marks, sources)
        rep = sr.measure(ledger, segments)
        result = sr.replay(rep)["results"][0]
        # A common perturbation of both pitches changes the entire vector length.
        lengths = []
        for scale in (1 - 10 / 402, 1 + 10 / 402):
            varied = [{**row, "pitch": str(402 * scale)} for row in marks]
            lengths.append(sr.measure(sr.calibrate(varied), segments)["results"][0]["length_um"])
        delta = (lengths[1] - lengths[0]) / 2
        self.assertAlmostEqual(result["u_shared_pitch_um"], delta, places=13)
        self.assertAlmostEqual(result["u_fit_and_pitch_um"], math.hypot(delta, result["u_fit_um"]))
        for bad in [{"pitch": "0.4"}, {"k": "0"}, {"expanded_u": "-1"}, {"config": "unlisted"}]:
            with self.assertRaises(ValueError):
                sr.calibrate(marks, [{**sources[0], **bad}])
        with self.assertRaises(ValueError):
            sr.calibrate(marks, sources * 2)
        sparse = [r for r in marks if int(r["index"]) < 2]
        short = sr.measure(sr.calibrate(sparse, sources), segments)["results"][0]
        self.assertGreater(short["u_shared_pitch_um"], 0)
        self.assertIsNone(short["u_fit_and_pitch_um"])
        rep["results"][0]["u_shared_pitch_um"] = 0
        with self.assertRaisesRegex(ValueError, "disagrees"):
            sr.export_csv(rep)

    def test_partial_reference_and_zero_length(self):
        marks = sr.read_csv(ROOT / "examples/marks.csv", sr.MARK)
        segments = sr.read_csv(ROOT / "examples/segments.csv", sr.LINE)
        reference = [{"config": segments[0]["config"], "reference": "control",
                      "pitch": "10", "expanded_u": "0.2", "k": "2", "unit": "um"}]
        zero = {**segments[0], "segment": "zero", "x2": segments[0]["x1"], "y2": segments[0]["y1"]}
        ledger = sr.calibrate(marks, reference)
        covered, absent, coincident = sr.measure(ledger, [*segments, zero])["results"]
        self.assertAlmostEqual(covered["u_shared_pitch_um"], covered["length_um"] * 0.01)
        self.assertIsNone(absent["u_shared_pitch_um"])
        self.assertIsNone(absent["u_fit_and_pitch_um"])
        self.assertEqual(coincident["u_shared_pitch_um"], 0)
        self.assertIsNone(coincident["u_fit_and_pitch_um"])
