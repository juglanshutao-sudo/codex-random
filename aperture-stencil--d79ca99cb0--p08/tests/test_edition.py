import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from stencil import BLOCK, compile_edition, parse_regions, raster

ROOT = Path(__file__).resolve().parents[1]


def render(source, w=5, h=3):
    stream = io.BytesIO()
    audit = raster(parse_regions(source.encode()), w, h, stream)
    return audit, stream.getvalue()[BLOCK:BLOCK + w * h]


class RegionSyntax(unittest.TestCase):
    def test_reject_frame_units_empty_invalid_geometry(self):
        for source, error in [
            ("fk5;circle(1,1,1)", "line 1"), ("circle(1,1,1)", "default is physical"),
            ("image\ncircle(1,1,2\")", "line 2"), ("image", "no area"),
            ("image;polygon(1,2,3,4,5,6)", "line 1"), ("image;box(1,1,0,3)", "positive"),
            ("image;annulus(1,1,3,2)", "inner radius"), ("image;circle(1,,2)", "plain pixel"),
            ("image;circle(1,1,1e309)", "finite"), ("image;circle(1,1,1)\nphysical", "line 2"),
            ("image; box(3,3,1,1) || circle(1,1,1)", "invalid"),
            ("image\n# composite(1,2,3)\ncircle(1,1,1)", "composite"),
        ]:
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, error):
                parse_regions(source.encode())

    def test_global_and_local_signs_and_quoted_text(self):
        s = parse_regions(b'global color=#aa0000 include=0\nimage; +box 2 2 2 2\ncircle(2,2,1) # text={include=1}')
        self.assertEqual([r.include for r in s], [True, False])
        self.assertEqual(s[0].args[-1], 0)
        self.assertTrue(parse_regions(b'image;circle(2,2,1) # text={a; b} include=1')[0].include)

    def test_union_difference_with_order_and_clipping(self):
        shapes = ["circle(2,2,1)", "-box(2,1,2,1)", "+circle(3,2,1)"]
        a, mask = render("image;" + ";".join(shapes))
        b, other = render("image;" + ";".join(shapes[::-1]))
        self.assertEqual(mask, other)
        self.assertEqual(mask, bytes([0]*5 + [1,1,1,1,0] + [0,1,1,0,0]))
        self.assertEqual((a["base_pixels"], a["exclude_union_pixels"], a["removed_from_base_pixels"]), (8,3,2))
        self.assertEqual(b["selected_pixels"], 6)

    def test_all_negative_and_disjoint(self):
        a, _ = render("image;-circle(1,1,.1);-circle(-10,0,1)")
        self.assertEqual((a["base"], a["selected_pixels"]), ("whole image", 14))
        a, _ = render("image;circle(-10,0,1);-circle(1,1,2)")
        self.assertEqual((a["selected_pixels"], a["removed_from_base_pixels"]), (0, 0))


class Editions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.output = self.folder / "v1"
        self.compile_args = ["compile", ROOT / "examples/field.reg", "--width", 28, "--height", 20, "--output", self.output]

    def cli(self, *argv):
        return subprocess.run([sys.executable, "-B", str(ROOT / "stencil.py"), *map(str, argv)],
                              capture_output=True, text=True)

    def test_end_to_end_write_probe_repeat_and_exclusive_output(self):
        self.assertEqual(self.cli(*self.compile_args).returncode, 0)
        audit = json.loads((self.output / "audit.json").read_text())
        self.assertEqual(audit["selected_pixels"], 93)
        self.assertEqual((self.output / "source.reg").read_bytes(), (ROOT / "examples/field.reg").read_bytes())
        self.assertEqual((self.output / "mask.fits").stat().st_size, 5760)
        probe = json.loads(self.cli("probe", self.output, 14, 10).stdout)
        self.assertFalse(probe["selected"])
        self.assertEqual([r["line"] for r in probe["matches"]], [5, 6])
        self.assertEqual(self.cli(*self.compile_args).returncode, 2)
        self.assertEqual(self.cli("probe", self.output, 0, 0).returncode, 2)
        replica = self.folder / "v2"
        self.assertEqual(self.cli(*self.compile_args[:-1], replica).returncode, 0)
        for p in self.output.iterdir():
            self.assertEqual(p.read_bytes(), (replica / p.name).read_bytes())

    def test_corrupt_edition(self):
        self.assertEqual(self.cli(*self.compile_args).returncode, 0)
        with (self.output / "mask.fits").open("ab") as f:
            f.write(b"bad")
        self.assertIn("integrity check failed", self.cli("probe", self.output, 2, 3).stderr)

    def test_bad_input_never_publishes(self):
        failure = self.cli("compile", ROOT / "examples/sky-frame.reg", "--width", 3, "--height", 4, "--output", self.output)
        self.assertEqual(failure.returncode, 2)
        self.assertIn("line 2", failure.stderr)
        self.assertFalse(self.output.exists())

    def test_partial_write_cleanup(self):
        def out_of_space(shapes, width, height, dest):
            dest.write(b"SIMPLE")
            raise OSError("simulated full volume")

        args = argparse.Namespace(width=28, height=20, output=self.output, regions=ROOT / "examples/field.reg")
        with patch("stencil.raster", side_effect=out_of_space), self.assertRaises(OSError):
            compile_edition(args)
        self.assertEqual(list(self.folder.iterdir()), [])
