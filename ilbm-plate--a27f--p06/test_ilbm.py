import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from examples.make_samples import PALETTE, ROWS, calibration, chunk, make

HERE = Path(__file__).resolve().parent
CLI = HERE / "plate.py"


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def convert(self, src, name="bundle"):
        source, dest = self.root / "source.iff", self.root / name
        source.write_bytes(src)
        result = subprocess.run([sys.executable, str(CLI), str(source), str(dest)],
                                capture_output=True, text=True)
        return result, dest

    def test_complete_pairs(self):
        for mode in (0,1,2):
            for comp in (0,1):
                with self.subTest(mask=mode,compression=comp):
                    data=calibration(mode,comp)
                    r,d=self.convert(data,f"out{mode}{comp}")
                    self.assertEqual(r.returncode,0,r.stderr)
                    expected_rgb=b"".join(PALETTE[3*i:3*i+3] for row in ROWS for i in row)
                    expected_mask={0:"ffff80ffff80",1:"ff008000ff00",2:"dddd80bbbb00"}[mode]
                    self.assertEqual((d/"color.ppm").read_bytes(),b"P6\n17 2\n255\n"+expected_rgb)
                    self.assertEqual((d/"opaque.pbm").read_bytes(),b"P4\n17 2\n"+bytes.fromhex(expected_mask))
                    manifest=json.loads((d/"provenance.json").read_bytes())
                    self.assertEqual(len(manifest["plane_rows"]),2*(2+(mode==1)))
                    body=next(c for c in manifest["chunks"] if c["id"]=="BODY")
                    last=body["data_offset"]
                    for span in manifest["plane_rows"]:
                        self.assertEqual(span["start"],last)
                        self.assertGreater(span["end"],last)
                        last=span["end"]
                    self.assertEqual(last,body["data_offset"]+body["size"])

    def test_unsupported_and_damaged_files(self):
        cases=[
          (make(b"",depth=6,mode=0x800),"HAM6"),(make(b"",depth=6,mode=0x80),"EHB"),
          (make(b"",depth=6,mode=None),"ambiguous"),(make(b"",mask=3),"lasso"),
          (make(b"",extra=chunk(b"PCHG",b"")),"PCHG"),(make(b"",compression=2),"compression"),
          (make(b"\xfb\xff",compression=1),"crosses"),(make(b"\x80",compression=1),"truncated"),
          (calibration()[:-1],"FORM size"),(make(b"\xff"*24,palette=PALETTE[:3]),"palette index"),
          (make(b"",extra=chunk(b"CMAP",PALETTE)),"duplicate"),(make(b"\x00"*25),"trailing"),
        ]
        for data, message in cases:
            with self.subTest(error=message):
                r,d=self.convert(data)
                self.assertEqual(r.returncode,2,r.stderr)
                self.assertIn(message,r.stderr)
                self.assertFalse(d.exists())

    def test_dynamic_ham_marker_refuses_even_with_static_header(self):
        result, destination = self.convert(make(bytes(24), extra=chunk(b"DYCP", b"")))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("DYCP", result.stderr)
        self.assertFalse(destination.exists())

    def test_existing_export_is_preserved(self):
        r,d=self.convert(calibration())
        self.assertEqual(r.returncode,0,r.stderr)
        (d/"note").write_text("retain")
        r,_=self.convert(calibration())
        self.assertEqual(r.returncode,2)
        self.assertEqual((d/"note").read_text(),"retain")


if __name__ == "__main__":
    unittest.main()
