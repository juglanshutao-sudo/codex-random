import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from stencil import BLOCK, measure_changes

ROOT = Path(__file__).resolve().parents[1]


def run(*args, ok=True):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "stencil.py"), *map(str, args)],
                            capture_output=True, text=True)
    if ok and result.returncode != 0:
        raise AssertionError(result.stderr)
    if not ok and result.returncode != 2:
        raise AssertionError(result.stdout)
    return result


class Difference(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def edition(self, name, body, width=7, height=4):
        source = self.dir / (name + ".reg")
        folder = self.dir / name
        source.write_text("image\n" + body + "\n")
        run("compile", source, "--width", width, "--height", height, "--output", folder)
        return folder

    def test_equal_area_shift_and_reversal_described_by_all_artifacts(self):
        a = self.edition("old", "box(3,2,3,1)")
        b = self.edition("new", "box(4,2,3,1)")
        out = self.dir / "diff"
        report = json.loads(run("compare", a, b, "--output", out).stdout)
        self.assertEqual((report["before_selected"], report["after_selected"], report["shared_pixels"]), (3,3,2))
        self.assertEqual((report["changed_pixels"], report["jaccard"]), (2, .5))
        self.assertEqual(report["added"], {"pixels": 1, "first": {"x": 5, "y": 2},
                                          "bounds": {"xmin": 5,"xmax": 5,"ymin": 2,"ymax": 2}})
        self.assertEqual(report["removed"]["first"], {"x": 2, "y": 2})
        self.assertEqual(json.loads((out / "comparison.json").read_text()), report)
        reverse = json.loads(run("compare", b, a).stdout)
        self.assertEqual(reverse["added"], report["removed"])
        self.assertEqual(reverse["removed"], report["added"])
        fits = (out / "changes.fits").read_bytes()
        self.assertEqual(sha256(fits).hexdigest(), report["changes_fits_sha256"])
        self.assertEqual(len(fits), BLOCK*2)
        payload = bytearray(28)
        payload[8], payload[11] = 2, 1
        self.assertEqual(fits[BLOCK:BLOCK+28], payload)
        self.assertTrue(fits.startswith(b"SIMPLE"))
        self.assertIn(b"0 unchanged, 1 added, 2 removed", fits[:BLOCK])
        with (out / "spans.csv").open(newline="") as f:
            self.assertEqual(list(csv.reader(f)), [
                ["change", "y", "x_first", "x_last"], ["removed", "2", "2", "2"], ["added", "2", "5", "5"]])
        self.assertIn("already exists", run("compare", a, b, "--output", out, ok=False).stderr)

    def test_disjoint_and_empty_masks(self):
        a = self.edition("off", "circle(-2,-2,.1)")
        b = self.edition("on", "circle(7,4,.1)")
        r = json.loads(run("compare", a, a).stdout)
        self.assertEqual((r["changed_pixels"], r["jaccard"], r["added"]["bounds"]), (0, 1, None))
        r = json.loads(run("compare", a, b).stdout)
        self.assertEqual((r["added"]["pixels"], r["removed"]["pixels"], r["jaccard"]), (1,0,0))
        c = self.edition("other", "circle(1,1,.1)")
        r = json.loads(run("compare", c, b).stdout)
        self.assertEqual((r["changed_pixels"], r["shared_pixels"], r["jaccard"]), (2,0,0))

    def test_mismatched_grid_or_corrupt_input_never_publishes(self):
        a = self.edition("a", "circle(2,2,1)")
        b = self.edition("b", "circle(2,2,1)", 4, 7)
        out = self.dir / "result"
        self.assertIn("different dimensions", run("compare", a,b,"--output",out,ok=False).stderr)
        with (a / "source.reg").open("ab") as f:
            f.write(b"# edited")
        self.assertIn("integrity", run("compare", a,b,"--output",out,ok=False).stderr)
        self.assertFalse(out.exists())

    def test_inconsistent_audit_or_nonbinary_pixel_rolls_back(self):
        a = self.edition("a", "circle(1,1,1)")
        out = self.dir / "result"
        audit_file, mask_file = a / "audit.json", a / "mask.fits"
        audit = json.loads(audit_file.read_text())
        audit["selected_pixels"] += 1
        audit_file.write_text(json.dumps(audit))
        self.assertIn("count disagrees", run("compare", a,a,"--output",out,ok=False).stderr)
        payload = bytearray(mask_file.read_bytes())
        payload[BLOCK] = 7
        mask_file.write_bytes(payload)
        audit["fits_sha256"] = sha256(payload).hexdigest()
        audit_file.write_text(json.dumps(audit))
        self.assertIn("non-binary", run("compare", a,a,"--output",out,ok=False).stderr)
        self.assertFalse(out.exists())
        self.assertEqual(list(self.dir.glob(".aperture-*")), [])

    def test_multiline_spans_merge_across_64k_chunks(self):
        width, height = 65540, 2
        old = bytearray(width * height)
        new = bytearray(width * height)
        new[65533:65539] = bytes([1])*6
        new[width+2:width+4] = bytes([1])*2
        old[width+4:width+6] = bytes([1])*2
        lines = io.StringIO()
        dest = io.BytesIO()
        r = measure_changes(io.BytesIO(old), io.BytesIO(new), width, height, dest, csv.writer(lines))
        self.assertEqual(list(csv.reader(io.StringIO(lines.getvalue())))[1:], [
            ["added","1","65534","65539"], ["added","2","3","4"], ["removed","2","5","6"]])
        self.assertEqual(r["added"]["bounds"], {"xmin":3, "xmax":65539, "ymin":1, "ymax":2})
        self.assertEqual((r["changed_pixels"], r["after_selected"]), (10,8))
