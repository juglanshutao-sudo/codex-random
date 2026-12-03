import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from geometry import Shape
from stencil import BLOCK

ROOT = Path(__file__).resolve().parents[1]


def call(*args):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "stencil.py"), *map(str, args)],
                            capture_output=True, text=True, check=True)
    return result.stdout


class ClosedBoundary(unittest.TestCase):
    def test_reviewed_fit_and_probe_across_equivalent_angles(self):
        with tempfile.TemporaryDirectory() as tmp:
            masks = []
            for angle in (60, 240, -120, 420, -300):
                edition = Path(tmp) / str(angle)
                source = edition.with_suffix(".reg")
                source.write_text(f"image;box(5,5,2,8,{angle})\n")
                call("compile", source, "--width", 9, "--height", 9, "--output", edition)
                fits = (edition / "mask.fits").read_bytes()
                masks.append(fits)
                with self.subTest(angle=angle):
                    self.assertEqual(sum(fits[BLOCK:BLOCK+81]), 17)
                    for x, expected in [(3, True), (7, True), (2, False), (8, False)]:
                        actual = json.loads(call("probe", edition, x, 5))
                        self.assertEqual((bool(fits[BLOCK + 4 * 9 + x - 1]), actual["selected"]),
                                         (expected, expected))
                        self.assertEqual(len(actual["matches"]), int(expected))
            self.assertTrue(all(m == masks[0] for m in masks))

    def test_one_float_inside_and_outside_true_sixty_degree_boundary(self):
        for width in (math.nextafter(2., 0.), 2., math.nextafter(2., 3.)):
            self.assertEqual(Shape("box", (5, 5, width, 8, 60)).contains(7, 5), width >= 2.)

    def test_ellipse_and_box_equivalent_under_axis_swap_or_half_turn(self):
        for kind in ("ellipse", "box"):
            for angle in (30, 45, 60, 89.25, 91, 125, -33.375):
                def coverage(axes, a):
                    s = Shape(kind, (5.125, 5.5, *axes, a))
                    return [s.contains(x, y) for x in range(1, 11) for y in range(1, 11)]
                with self.subTest(kind=kind, angle=angle):
                    expected = coverage((4.75, 1.25), angle)
                    self.assertEqual(coverage((4.75, 1.25), angle - 180), expected)
                    self.assertEqual(coverage((1.25, 4.75), angle + 90), expected)

    def test_equal_axis_ellipse_is_a_closed_circle_at_every_angle(self):
        for angle in (0, 30, 45, 57.1, 240, -120):
            for radius in (math.nextafter(5., 0.), 5., math.nextafter(5., 6.)):
                with self.subTest(angle=angle, radius=radius):
                    self.assertEqual(Shape("ellipse", (1, 1, radius, radius, angle)).contains(4, 5),
                                     radius >= 5.)

    def test_legacy_boundary_mask_preserves_stored_pixel_and_identifies_mismatch(self):
        # Recreate the old stored pixel and matching checksum; source is unchanged.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, edition = folder / "a.reg", folder / "edition"
            source.write_text("image;box(5,5,2,8,240)")
            call("compile", source, "--width", 9, "--height", 9, "--output", edition)
            mask = edition / "mask.fits"
            payload = bytearray(mask.read_bytes())
            for x in (3, 7):
                payload[BLOCK + 4 * 9 + x - 1] = 0
            mask.write_bytes(payload)
            path = edition / "audit.json"
            audit = json.loads(path.read_text())
            audit.update(fits_sha256=hashlib.sha256(payload).hexdigest(), base_pixels=15,
                         selected_pixels=15, selected_area_pixel2=15)
            audit["shapes"][0]["centers_in_frame"] = 15
            path.write_text(json.dumps(audit))
            result = json.loads(call("probe", edition, 7, 5))
            self.assertFalse(result["selected"])
            self.assertTrue(result["source_selected_now"])
            self.assertIn("Recompile", result["warning"])
