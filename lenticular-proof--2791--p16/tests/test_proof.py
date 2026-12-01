import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        for i in range(3):
            image = Image.new("RGB", (24, 15))
            image.putdata([(i * 80, x, y) for y in range(15) for x in range(24)])
            image.save(self.base / f"f{i}.png")
        self.plan = {
            "schema": 1, "dpi": "300", "lpi": "50", "phase": "0",
            "ridges": "vertical", "order": "forward",
            "frames": ["f0.png", "f1.png", "f2.png"],
            "calibration": {"step": "0.1", "side": 2, "span_mm": 100}
        }
        self.save()

    def save(self):
        (self.base / "plan.json").write_text(json.dumps(self.plan))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "proof.py"), *args],
                              cwd=self.base, capture_output=True, text=True)

    def build(self):
        result = self.cli("build", "plan.json", "out")
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.base / "out"

    def test_exact_columns_png_density_and_readback(self):
        out = self.build()
        with Image.open(out / "interlaced.png") as im:
            self.assertAlmostEqual(im.info["dpi"][0], 300, delta=0.013)
            self.assertEqual([im.getpixel((x, 7)) for x in range(24)],
                             [(80 * ((x // 2) % 3), x, 7) for x in range(24)])
        report = json.loads((out / "preflight.json").read_text())
        self.assertTrue(report["passed"])
        self.assertEqual([v["sample_lines"] for v in report["views"]], [8, 8, 8])
        self.assertEqual(report["nominal_size_mm"], [2.032, 1.27])

    def test_noninteger_half_pixel_boundary_phase_and_reversed_rows(self):
        self.plan.update(lpi="60", phase="-0.1", ridges="horizontal", order="reverse")
        self.save()
        out = self.build()
        with Image.open(out / "interlaced.png") as im:
            self.assertEqual([im.getpixel((4, y))[0] // 80 for y in range(15)],
                             [2, 2, 1, 1, 0] * 3)
        with Image.open(out / "pitch-chart.png") as chart:
            self.assertGreater(chart.height, chart.width)

    def test_true_fractional_period(self):
        self.plan.update(lpi="64")
        self.save()
        out = self.build()
        with Image.open(out / "interlaced.png") as im:
            # 4.6875 px per lens, assigning pixel centres, no pitch rounding.
            self.assertEqual([im.getpixel((x, 3))[0] // 80 for x in range(15)],
                             [0,0,1,2,2,0,1,1,2,0,0,1,2,2,0])

    def test_reaudit_finds_corruption_and_phase_error(self):
        out = self.build()
        artifact = out / "interlaced.png"
        with Image.open(artifact) as source:
            changed = source.copy()
        changed.putpixel((3, 8), (255, 255, 255))
        changed.save(self.base / "changed.png", dpi=(300, 300))
        result = self.cli("check", "plan.json", "changed.png", "damaged")
        self.assertEqual(result.returncode, 1, result.stderr)
        r = json.loads((self.base / "damaged/preflight.json").read_text())
        self.assertEqual(sum(v["wrong_pixels"] for v in r["views"]), 1)
        self.plan["phase"] = "0.3333333"
        self.save()
        self.assertEqual(self.cli("check", "plan.json", str(artifact), "wrong-phase").returncode, 1)

    def test_missing_density_fails(self):
        out = self.build()
        with Image.open(out / "interlaced.png") as source:
            source.save(self.base / "undimensioned.png")
        self.assertEqual(self.cli("check", "plan.json", "undimensioned.png", "nodpi").returncode, 1)
        report = json.loads((self.base / "nodpi/preflight.json").read_text())
        self.assertFalse(report["density_passed"])

    def test_rejects_undersampled_plan_without_partial_outputs(self):
        self.plan.update(lpi="101")
        self.save()
        result = self.cli("build", "plan.json", "out")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("one pixel", result.stderr)
        self.assertFalse((self.base / "out").exists())

    def test_initialise_reopen_and_output_collision(self):
        (self.base / "jobs").mkdir()
        result = self.cli("init", "jobs/flip.json", "f2.png", "f0.png", "--dpi", "300", "--lpi", "50")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.base / "jobs/flip.json").read_text())["frames"],
                         ["../f2.png", "../f0.png"])
        self.assertEqual(self.cli("build", "jobs/flip.json", "out").returncode, 0)
        result = self.cli("build", "jobs/flip.json", "out")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.base / "out/interlaced.png").exists())

    def test_pitch_chart_physical_tick_spacing_and_five_distinct_bands(self):
        outcome = self.cli("chart", "plan.json", "cal")
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        with Image.open(self.base / "cal/pitch-chart.png") as im:
            im.load()
            mm = lambda value: round(value * 300 / 25.4)
            # Tick centres physically 25 mm apart even after metadata quantization.
            axis = im.height - mm(9)
            for end in (mm(23), mm(23) + mm(25)):
                self.assertEqual(im.getpixel((end, axis - mm(1))), 0)
            spacing = mm(25) / im.info["dpi"][0] * 25.4
            self.assertAlmostEqual(spacing, 25, delta=0.05)
            fingerprints = set()
            for i in range(5):
                y = mm(17) + i * mm(5) + 1
                band = im.crop((mm(23), y, mm(23)+mm(100), y+1))
                fingerprints.add(band.tobytes())
            self.assertEqual(len(fingerprints), 5)

    def test_mismatched_and_transparent_sources_fail_cleanly(self):
        for mode, size, message in (("RGB", (25, 15), "dimensions differ"),
                                    ("RGBA", (24, 15), "opaque")):
            with self.subTest(mode=mode):
                Image.new(mode, size).save(self.base / "f2.png")
                result = self.cli("build", "plan.json", "out")
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertFalse((self.base / "out").exists())
