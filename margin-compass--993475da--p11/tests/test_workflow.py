import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

from margin_compass.corpus import SPLITS
from margin_compass.estimate import MODEL, digest, estimate, load_model, load_page
from margin_compass.workflow import inspect, export

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "example" / "press-sheet.jpg"


class DeskewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.model = load_model()

    def test_angle_sign_and_export_readback(self):
        r = inspect(SOURCE, self.out / "review", MODEL)
        self.assertEqual(r["status"], "suggested")
        self.assertAlmostEqual(r["source_skew_ccw_deg"], 3.2, delta=0.18)
        f = export(SOURCE, self.out / "review/review.json", self.out / "done", "AM", 3.2, "Measured baseline.")
        saved = self.out / "done/corrected.png"
        self.assertEqual(f["applied_rotation_ccw_deg"], -3.2)
        self.assertEqual(f["output_sha256"], digest(saved))
        self.assertGreater(f["output_size"][0], f["source_size"][0])
        self.assertAlmostEqual(estimate(load_page(saved), self.model)["source_skew_ccw_deg"], 0, delta=0.18)

    def test_accepted_export_and_existing_dest(self):
        inspect(SOURCE, self.out / "r", MODEL)
        args = (SOURCE, self.out / "r/review.json", self.out / "done", "AM")
        f = export(*args)
        self.assertEqual(f["decision"], "accepted")
        with self.assertRaisesRegex(ValueError, "already exists"):
            export(*args)
        self.assertEqual(f["output_sha256"], digest(self.out / "done/corrected.png"))

    def test_blank_needs_manual_decision(self):
        source = self.out / "blank.png"
        Image.new("L", (450, 340), 255).save(source)
        r = inspect(source, self.out / "r", MODEL)
        self.assertIn("insufficient_text", r["reasons"])
        self.assertIsNone(r["source_skew_ccw_deg"])
        args = (source, self.out / "r/review.json", self.out / "done", "AM")
        with self.assertRaisesRegex(ValueError, "Manual review"):
            export(*args)
        for invalid in (float("nan"), float("inf"), -46):
            with self.assertRaises(ValueError):
                export(*args, invalid, "Test")
        with self.assertRaisesRegex(ValueError, "reason"):
            export(*args, 0)
        self.assertEqual(export(*args, 0, "Intentional blank.")["output_size"], [450, 340])

    def test_uncertain_and_nontext(self):
        a = load_page(SOURCE)
        # Opposite angle across the center fold of a combined sheet.
        reverse = a.rotate(-6.4, Image.Resampling.BICUBIC, fillcolor="white")
        a.paste(reverse.crop((0, 500, 860, 1000)), (0, 500))
        self.assertIn("bands_disagree", estimate(a, self.model)["reasons"])
        drawing = Image.new("L", (450, 350), 255)
        d = ImageDraw.Draw(drawing)
        d.ellipse((50, 40, 300, 260), fill=30)
        self.assertEqual(estimate(drawing, self.model)["status"], "review")
        noise = Image.fromarray(np.random.default_rng(18).integers(0, 256, (340, 400), dtype=np.uint8))
        self.assertEqual(estimate(noise, self.model)["status"], "review")

    def test_bound_to_original_bytes(self):
        r = inspect(SOURCE, self.out / "r", MODEL)
        other = self.out / "other.png"
        Image.new("RGB", (20, 30)).save(other)
        with self.assertRaisesRegex(ValueError, "no longer match"):
            export(other, self.out / "r/review.json", self.out / "done", "AM")
        self.assertFalse((self.out / "done").exists())
        self.assertEqual(r["preview_sha256"], digest(self.out / "r/preview.png"))

    def test_held_out_groups_and_metrics(self):
        h = json.loads((ROOT / "evidence/holdout.json").read_text())
        self.assertEqual(h["model_sha256"], digest(MODEL))
        for k in ("fonts", "layouts"):
            self.assertFalse(set(self.model[k]) & set(h["test_" + k]))
        self.assertGreater(h["seed_range"][0], self.model["seed_range"][1])
        self.assertEqual(len(h["rows"]), SPLITS["holdout"][-1])
        errors = [abs(r["truth_deg"] - r["learned_deg"]) for r in h["rows"]]
        self.assertAlmostEqual(float(np.mean(errors)), h["v1_learned_all_estimable"]["mae_deg"], places=3)
        self.assertLess(h["v1_learned_all_estimable"]["mae_deg"], h["v0_coarse"]["mae_deg"])

    def test_continuous_baselines_match_per_page_errors(self):
        h = json.loads((ROOT / "evidence/holdout.json").read_text())
        for metric, field in (("unfitted_centroid", "centroid_deg"),
                              ("unfitted_parabola", "parabola_deg")):
            errors = [abs(row[field] - row["truth_deg"]) for row in h["rows"]
                      if row[field] is not None]
            self.assertEqual(h[metric]["count"], len(errors))
            self.assertAlmostEqual(h[metric]["mae_deg"], sum(errors) / len(errors), places=3)

    def test_multipage_input(self):
        path = self.out / "pages.tiff"
        page = Image.new("RGB", (30, 40))
        page.save(path, save_all=True, append_images=[page])
        with self.assertRaisesRegex(ValueError, "one page"):
            inspect(path, self.out / "r", MODEL)


if __name__ == "__main__":
    unittest.main()
