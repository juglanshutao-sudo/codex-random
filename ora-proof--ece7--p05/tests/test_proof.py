from io import BytesIO
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

def png(color, size=(2, 1)):
    buffer = BytesIO()
    Image.new("RGBA", size, color).save(buffer, "PNG")
    return buffer.getvalue()

def make_ora(path, stack, reference=None, **extra):
    with zipfile.ZipFile(path, "w") as archive:
        files = {"mimetype": b"image/openraster",
                 "stack.xml": f'<image version="0.0.6" w="2" h="1"><stack>{stack}</stack></image>'.encode(),
                 "red.png": png("red"), "blue.png": png("blue"), "white.png": png("white")}
        if reference is not None:
            files["mergedimage.png"] = reference
        files.update(extra)
        for name, data in files.items():
            archive.writestr(name, data)

class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.source = self.tmp / "painting.ora"
        self.out = self.tmp / "audit"

    def run_tool(self, *options):
        return subprocess.run([sys.executable, ROOT / "ora_proof.py", self.source, self.out, *options],
                              capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})

    def test_isolated_group(self):
        make_ora(self.source, '<stack opacity="0.5"><layer src="blue.png"/><layer src="red.png"/></stack><layer src="white.png"/>', png((127,127,255,255)))
        result = self.run_tool("--probe", "0,0")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["comparison"]["status"], "match")
        self.assertEqual(Image.open(self.out/"composite.png").getpixel((0,0)), (127,127,255,255))
        self.assertEqual(report["probe"]["trace"][-1]["after"], [127,127,255,255])

    def test_through_group(self):
        make_ora(self.source, '<stack isolation="auto" opacity="0.5"><layer src="blue.png"/><layer src="red.png"/></stack><layer src="white.png"/>', png((127,63,191,255)))
        self.assertEqual(self.run_tool().returncode, 0)
        self.assertEqual(Image.open(self.out/"composite.png").getpixel((0,0)), (127,63,191,255))

    def test_clipped_offset_and_diff(self):
        make_ora(self.source, '<layer name="edge" src="blue.png" x="-1"/><layer src="red.png"/>', png("red"))
        self.assertEqual(self.run_tool().returncode, 1)
        report = json.loads((self.out/"report.json").read_text())
        self.assertEqual(report["comparison"]["bbox"], [0,0,1,1])
        self.assertEqual(report["comparison"]["over_tolerance"], 1)

    def test_missing_reference(self):
        make_ora(self.source,'<layer src="red.png"/>')
        self.assertEqual(self.run_tool().returncode, 3)
        self.assertTrue((self.out/"composite.png").exists())
        self.assertFalse((self.out/"difference.png").exists())

    def test_refuse_unsupported_and_unsafe(self):
        for stack in ['<layer src="red.png" composite-op="vendor:warp"/>',
                      '<layer src="../red.png"/>','<layer src="red.png" opacity="NaN"/>',
                      '<layer src="missing.png"/>','<text/>']:
            with self.subTest(stack=stack):
                make_ora(self.source, stack, png("red"))
                self.assertEqual(self.run_tool().returncode, 2)
                self.assertFalse(self.out.exists())

    def test_separable_blend_with_partial_backdrop(self):
        # Both alphas are 128. Red over blue has zero multiply term and magenta screen term.
        for mode, expected in [("multiply",(85,0,85,192)),("screen",(170,0,170,192))]:
            with self.subTest(mode=mode):
                make_ora(self.source, f'<layer src="r.png" composite-op="svg:{mode}"/><layer src="b.png"/>',
                         png(expected), **{"r.png":png((255,0,0,128)), "b.png":png((0,0,255,128))})
                output=self.tmp/mode
                result=subprocess.run([sys.executable,ROOT/"ora_proof.py",self.source,output],capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                with Image.open(output/"composite.png") as im:
                    self.assertEqual(im.getpixel((1,0)),expected)

    def test_hidden_rgb_and_tolerance(self):
        make_ora(self.source,'<layer src="red.png" visibility="hidden"/>',png((40,70,99,0)))
        self.assertEqual(self.run_tool().returncode,0)
        report=json.loads((self.out/"report.json").read_text())
        self.assertEqual(report["comparison"]["raw_different_pixels"],2)
        self.assertEqual(report["comparison"]["visible_different_pixels"],0)

    def test_tolerance_keeps_measured_peak(self):
        make_ora(self.source,'<layer src="red.png"/>',png((254,0,0,255)))
        self.assertEqual(self.run_tool("--tolerance","1").returncode,0)
        report=json.loads((self.out/"report.json").read_text())
        self.assertEqual(report["comparison"]["max_delta"],1)
        self.assertEqual(report["comparison"]["over_tolerance"],0)

    def test_bad_reference_and_duplicate_member(self):
        make_ora(self.source,'<layer src="red.png"/>',png("red",(3,1)))
        self.assertEqual(self.run_tool().returncode,2)
        self.assertFalse(self.out.exists())
        import warnings
        with warnings.catch_warnings(), zipfile.ZipFile(self.source, "a") as archive:
            warnings.simplefilter("ignore", UserWarning)
            archive.writestr("stack.xml", "<image/>")
        self.assertIn("duplicate",self.run_tool().stderr)

    def test_existing_destination(self):
        self.out.mkdir()
        (self.out/"keep").write_text("preserved")
        make_ora(self.source,'<layer src="red.png"/>',png("red"))
        self.assertEqual(self.run_tool().returncode,2)
        self.assertEqual(list(self.out.iterdir()),[self.out/"keep"])

if __name__ == "__main__":
    unittest.main()
