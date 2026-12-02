import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bracket_manifest import timestamp
from examples.make_captures import capture

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "bracket_manifest.py")]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def report(self, *flags, code=0, root=None):
        result = subprocess.run([*CLI, str(root or self.root), *flags], text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr)
        report = json.loads(result.stdout)
        paths = [p for group in report["groups"] for p in group["paths"]]
        self.assertCountEqual(paths, report["frames"].keys())
        return report

    def shoot(self, offsets=(-2, 0, 2), *, serial="body01", times=(0, 1, 2), **kwargs):
        for i, (bias, time) in enumerate(zip(offsets, times)):
            capture(self.root / f"{i}.jpg", serial, time, bias, **kwargs)

    def test_demo(self):
        demo = self.report(code=1, root=ROOT/"examples/captures")
        self.assertEqual(demo["summary"], {"frames": 15, "complete_groups": 2, "review_frames": 9})
        exact, duplicate, missing, tie, inferred = demo["groups"]
        self.assertEqual(exact["paths"], ["Z7.jpg", "Z9.jpg", "Z1.jpg"])
        self.assertEqual(duplicate["repeated_ev"], [0])
        self.assertEqual(missing["missing_ev"], [0])
        self.assertEqual(tie["reasons"], ["ambiguous_capture_order"])
        self.assertEqual(inferred["relative_to_first_ev"], [0, 2, 4])

    def test_back_to_back_and_nonascending_pattern(self):
        self.shoot((0, -2, 2) * 2, times=range(6))
        out = self.report("--pattern=0,-2,2")
        self.assertEqual([g["paths"] for g in out["groups"]], [["0.jpg","1.jpg","2.jpg"],["3.jpg","4.jpg","5.jpg"]])

    def test_read_failure_survives(self):
        self.shoot()
        (self.root/"bad.JPG").write_bytes(b"!")
        out = self.report(code=1)
        self.assertEqual(out["frames"]["bad.JPG"]["issue"], "unreadable")
        self.assertEqual(out["summary"]["complete_groups"], 1)

    def test_serial_override_and_conflict(self):
        self.shoot(serial=None)
        self.assertEqual(self.report(code=1)["summary"]["review_frames"], 3)
        self.assertEqual(self.report("--single-camera", "kiosk")["groups"][0]["camera"], ["operator","kiosk"])
        self.shoot()
        capture(self.root/"x.jpg", "OTHER", 6, 0)
        self.assertEqual(subprocess.run([*CLI, str(self.root), "--single-camera", "kiosk"], capture_output=True).returncode, 2)

    def test_overlapping_precision_even_if_filename_sorts(self):
        capture(self.root/"a.jpg", "A", 0, -2, subsec="1")
        capture(self.root/"b.jpg", "A", 0, 0, subsec="15")
        capture(self.root/"c.jpg", "A", 0, 2, subsec="19")
        self.assertEqual(self.report(code=1)["groups"][0]["reasons"], ["ambiguous_capture_order"])

    def test_counter_and_subsecond_order(self):
        for i, bias in enumerate((2, -2, 0)):
            capture(self.root/f"{i}.jpg", "A", 0, bias, number={-2:40, 0:41, 2:42}[bias])
        self.assertEqual(self.report()["groups"][0]["paths"], ["1.jpg","2.jpg","0.jpg"])
        for i, sub in enumerate(("511", "00", "5")):
            capture(self.root/f"{i}.jpg", "A", 0, (2,-2,0)[i], subsec=sub)
        self.assertEqual(self.report(code=1)["summary"]["review_frames"], 3)
        capture(self.root/"2.jpg", "A", 0, 0, subsec="50")
        self.assertEqual(self.report()["summary"]["complete_groups"], 1)

    def test_max_gap_inclusive(self):
        self.shoot(times=(0, 3, 6))
        self.assertEqual(self.report("--max-gap", "3")["summary"]["complete_groups"], 1)
        self.assertEqual(self.report("--max-gap", "2.999", code=1)["summary"]["review_frames"], 3)

    def test_timezone(self):
        a = timestamp({"captured":"2025:01:01 00:15:01", "utc_offset":"+01:00", "subsecond":"040"})
        b = timestamp({"captured":"2024:12:31 23:15:01", "utc_offset":"+00:00", "subsecond":"040"})
        self.assertEqual(a, b)

    def test_tagged_bias_contradicts_actual_settings(self):
        self.shoot(shutter=400)
        group = self.report(code=1)["groups"][0]
        self.assertEqual(group["reasons"], ["settings_disagree_with_bias"])
        self.assertEqual(group["settings_check"]["relative_to"], "0.jpg")
        last = group["settings_check"]["comparisons"][-1]
        self.assertEqual((last["path"], last["tag_delta_ev"], last["settings_delta_ev"]), ("2.jpg", 4, 0))

    def test_cross_check_uses_iso_and_squared_aperture(self):
        # Same shutter; aperture change gives two stops, ISO change gives another two.
        for i, (bias, aperture, iso) in enumerate([(-2, 8, 100), (0, 4, 100), (2, 4, 400)]):
            capture(self.root/f"{i}.jpg", "A", i, bias, shutter=400, aperture=aperture, iso=iso)
        g = self.report()["groups"][0]
        self.assertEqual([t["settings_delta_ev"] for t in g["settings_check"]["comparisons"]], [2, 4])

    def test_partial_settings_can_flag_contradictory_pair(self):
        self.shoot(shutter=400)
        capture(self.root/"0.jpg", "body01", 0, -2)
        g = self.report(code=1)["groups"][0]
        self.assertEqual(g["settings_check"]["relative_to"], "1.jpg")
        self.assertEqual([c["path"] for c in g["settings_check"]["comparisons"]], ["2.jpg"])

    def test_sparse_metered(self):
        self.shoot((None, None), times=(0,1), shutter=50)
        self.assertEqual(self.report(code=1)["groups"][0]["reasons"], ["metered_run_length"])

    def test_invalid_input_keeps_prior_report(self):
        saved = self.root/"report.json"
        saved.write_text("prior")
        run = subprocess.run([*CLI,str(self.root),"-o",str(saved)], capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(saved.read_text(), "prior")
        self.shoot()
        run = subprocess.run([*CLI, str(self.root), "-o", str(saved)], capture_output=True)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(saved.read_text())["summary"]["frames"], 3)
