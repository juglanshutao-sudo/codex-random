import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from thinwitness import Bitmap, decode, metrics, thin, create_bundle

HERE = Path(__file__).resolve().parent


def drawing(*rows):
    return decode((f"P1\n{len(rows[0])} {len(rows)}\n"+"\n".join(rows)).encode())


def bits(image):
    return ["".join(str(image.pixels[i]) for i in row) for row in image.rows()]


class CodecTests(unittest.TestCase):
    def test_plain_comments_compact_whitespace_and_trailing_commentary(self):
        a = decode(b"P1\r# x\r3\v2\n101\n# row\n0 1 0\ntrailer")
        self.assertEqual(bits(a), ["101","010"])

    def test_raw_padding_polarity_and_raster_whitespace(self):
        for first in (9,10,13,32,35,0,255):
            im = decode(b"P4\n9 1\n"+bytes((first,255)))
            self.assertEqual(bits(im), [f"{first:08b}1"])
            self.assertTrue(im.pbm().endswith(bytes((first,128))))
        self.assertEqual(bits(decode(b"P4\r\n3 1\r\n\xa0")), ["101"])
        self.assertEqual(bits(decode(b"P4\n8 1# height\n#")), ["00100011"])

    def test_invalid_headers_and_short_or_extra_raw(self):
        for data in (b"P2\n1 1\n0", b"P1\n0 1\n", b"P1\n1 2\n0",
                     b"P1\n1 1\nX", b"P4\n2 -1\n", b"P4\n2 2\n\xff",
                     b"P4\n1 1\n\x00P4\n1 1\n\x00", b"P1\n2000000 1\n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode(data)


class GeometryTests(unittest.TestCase):
    def check(self, rows, components, holes):
        im = drawing(*rows)
        original = im.pixels.copy()
        witness = thin(im)
        for step in witness["steps"]:
            self.assertEqual((step["after"]["components"],step["after"]["holes"]), (components,holes))
            self.assertEqual(sum(b-a for _,a,b in step["runs"]),step["removed"])
            for y,a,b in step["runs"]:
                for x in range(a,b):
                    idx = im.index(x,y)
                    self.assertEqual(original[idx],1)
                    original[idx]=0
        self.assertEqual(original, im.pixels)
        self.assertEqual([s["removed"] for s in thin(im)["steps"]], [0,0])
        return im

    def test_isolated_square_empty_full_line(self):
        for rows, k in ((["1"],1),(["000"],0),(["111111"],1),(["11","11"],1),
                        (["1111"]*4,1)):
            with self.subTest(rows=rows):
                out = self.check(rows,k,0)
                if len(rows)>1: self.assertEqual(out.pixels.count(1),1)

    def test_exterior_touch_diagonal_and_spikes(self):
        out = self.check(["11111","10001","10001","11111"],1,1)
        self.assertLess(out.pixels.count(1),14)
        self.check(["1000","0100","0010","0001"],1,0)
        self.check(["01110","11011","01110"],1,1)
        im = self.check(["00100","00100","11111","00100","00100"],1,0)
        self.assertEqual(metrics(im)["endpoints"],4)

    def test_reference_published_skimage_example(self):
        im = drawing("0100000", *(["0011100"]*5), "0000000")
        thin(im)
        self.assertEqual(bits(im),["0100000","0010000","0001000","0001000",
                                   "0001000","0000000","0000000"])

    def test_exhaustive_all_3_by_3(self):
        for mask in range(512):
            im = Bitmap(3,3)
            for i in range(9):
                im.pixels[im.index(i%3,i//3)] = (mask>>i)&1
            self.check(bits(im),metrics(im)["components"],metrics(im)["holes"])


class WorkflowTests(unittest.TestCase):
    def test_cli_outputs_and_existing_destination(self):
        source = HERE/"examples/typeproof.pbm"
        with tempfile.TemporaryDirectory() as stage:
            output = Path(stage)/"bundle"
            cli = [sys.executable,str(HERE/"thinwitness.py"),str(source),str(output)]
            run = subprocess.run(cli, capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            data = (output/"skeleton.pbm").read_bytes()
            self.assertEqual(metrics(decode(data)),dict(pixels=38,components=2,holes=2,endpoints=3))
            self.assertNotEqual(subprocess.run(cli,capture_output=True).returncode,0)
            self.assertEqual((output/"skeleton.pbm").read_bytes(),data)

    def test_witness_identifies_source_bytes_and_canonical_pixels(self):
        with tempfile.TemporaryDirectory() as d:
            reports = []
            for i, data in enumerate((b"P1\n2 2\n11\n11\n",
                                      b"P4\n2 2\n\xff\xff")):
                path = Path(d)/str(i)
                path.write_bytes(data)
                report = create_bundle(path,Path(d)/f"bundle{i}")
                self.assertEqual(report["source_file_sha256"],hashlib.sha256(data).hexdigest())
                reports.append(report)
            self.assertNotEqual(reports[0]["source_file_sha256"], reports[1]["source_file_sha256"])
            for field in ("input_p4_sha256", "output_p4_sha256", "steps"):
                self.assertEqual(reports[0][field],reports[1][field])

    def test_bad_input_leaves_no_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"bad"
            src.write_bytes(b"P4\n9 1\n\x00")
            target=Path(d)/"result"
            with self.assertRaises(ValueError): create_bundle(src,target)
            self.assertFalse(target.exists())
