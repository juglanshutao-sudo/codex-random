import csv
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from touchstone import read


ROOT = Path(__file__).resolve().parent
HAND = ROOT/"examples"/"hand"
BENCH = ROOT/"examples"/"bench"


class RecoverTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, m, l, r, flags=("1","1"), out="result"):
        return subprocess.run([sys.executable, "-B", str(ROOT/"fixture_peel.py"),
                               str(m), str(l), str(r), "--left-outer",flags[0],
                               "--right-outer",flags[1],"--out",str(self.root/out)],
                              text=True,capture_output=True)

    def quality(self):
        with (self.root/"result"/"quality.csv").open() as f:
            return list(csv.DictReader(f))

    def custom(self, name, text):
        path = self.root/name
        path.write_text(text)
        return path

    def test_external_file_to_saved_reference(self):
        p = self.run_cli(BENCH/"measured.s2p",BENCH/"ind.s2p",BENCH/"right.s2p")
        self.assertEqual(p.returncode,0,p.stderr)
        # A second reader consumes the emitted RI columns in file order.
        out = self.root/"result"/"dut.s2p"
        np.testing.assert_allclose(np.loadtxt(out,comments=("!","#")),
                                   np.loadtxt(BENCH/"expected.s2p",comments=("!","#")),rtol=0,atol=1e-12)
        self.assertEqual(len(read(out).hz),10)
        self.assertLess(max(float(r["residual"]) for r in self.quality()),1e-12)

    def test_hand_and_overwrite(self):
        files = [HAND/n for n in ("measured.s2p","left.s2p","right.s2p")]
        self.assertEqual(self.run_cli(*files).returncode,0)
        out = self.root/"result"/"dut.s2p"
        expected = [0,0,.6,0,.2,0,0,0]
        np.testing.assert_allclose(np.loadtxt(out,comments=("!","#"))[:,1:],
                                   np.tile(expected,(2,1)),atol=1e-12)
        original = out.read_bytes()
        self.assertEqual(self.run_cli(*files).returncode,2)
        self.assertEqual(out.read_bytes(),original)

    def test_both_fixture_orientations(self):
        # Swap the *whole bench*: the asymmetric former right fixture becomes
        # the new left fixture. Flip its file too, so file port 2 is now outer.
        def flipped(source, name):
            rows = np.loadtxt(source,comments=("!","#"))
            rows[:,1:] = rows[:,1:].reshape(-1,4,2)[:,::-1].reshape(-1,8)
            path = self.root/name
            np.savetxt(path,rows,header="Hz S RI R 50",comments="# ")
            return path
        measured = flipped(BENCH/"measured.s2p","m.s2p")
        left = flipped(BENCH/"right.s2p","l.s2p")
        expected = flipped(BENCH/"expected.s2p","gold.s2p")
        p = self.run_cli(measured,left,BENCH/"ind.s2p",flags=("2","2"))
        self.assertEqual(p.returncode,0,p.stderr)
        np.testing.assert_allclose(np.loadtxt(self.root/"result"/"dut.s2p",comments=("!","#")),
                                   np.loadtxt(expected,comments=("!","#")),atol=1e-12,rtol=0)

    def test_bad_point_retains_usable_points(self):
        condition = self.custom("left.s2p","# Hz S RI R 50\n1e9 0 0 .5 0 .5 0 0 0\n2e9 0 0 1e-6 0 1e-6 0 0 0\n")
        p = self.run_cli(HAND/"measured.s2p",condition,HAND/"right.s2p")
        self.assertEqual(p.returncode,3,p.stderr)
        rows = self.quality()
        self.assertIn("fixture condition",rows[1]["reason"])
        self.assertEqual(rows[0]["status"],"ok")
        self.assertFalse((self.root/"result"/"dut.s2p").exists())
        self.assertEqual(len(read(self.root/"result"/"dut-valid-only.s2p").hz),1)

    def test_same_path_new_contents(self):
        path = self.root/'left.s2p'
        path.write_bytes((HAND/'left.s2p').read_bytes())
        fingerprints = []
        for out in ('one','two'):
            self.assertEqual(self.run_cli(HAND/'measured.s2p',path,HAND/'right.s2p',out=out).returncode,0)
            entry=json.loads((self.root/out/'summary.json').read_text())['input_records']['left']
            self.assertEqual(entry['sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(entry['points'],2)
            fingerprints.append(entry['sha256'])
            path.write_bytes(path.read_bytes()+b'! another fixture revision\n')
        self.assertNotEqual(*fingerprints)

    def test_zero_transmission(self):
        z = self.custom("zero.s2p","# Hz S RI R 50\n1e9 0 0 0 0 .5 0 0 0\n2e9 0 0 0 0 .5 0 0 0\n")
        p = self.run_cli(HAND/"measured.s2p",z,HAND/"right.s2p")
        self.assertEqual(p.returncode,3,p.stderr)
        self.assertIn("left: |S21|",self.quality()[0]["reason"])
        self.assertEqual(list((self.root/"result").glob("*.s2p")),[])

    def test_db_ri_and_ma(self):
        db = self.custom("db.s2p","# S R 50 DB kHz\n1000 -6.020599913279624 90 0 0 -20 180 -40 -90\n")
        ma = self.custom("ma.s2p","#\n.001 .5 90 1 0 .1 180 .01 -90\n")
        ri = self.custom("ri.s2p","# RI Hz\n1e6 0 .5 1 0 -.1 0 0 -.01\n")
        for sample in (ma,db):
            self.assertEqual(read(sample).hz,read(ri).hz)
            np.testing.assert_allclose(read(sample).s,read(ri).s,atol=1e-14)

    def test_malformed_and_mismatched_inputs(self):
        datum = "0 0 .8 0 .8 0 0 0"
        variants = [
            ("# Hz S RI R 75\n1e9 "+datum+"\n2e9 "+datum,"R=75"),
            ("# Hz S RI R 50\n1e9 "+datum+"\n2.01e9 "+datum,"grid point 2"),
            ("# Hz S RI R 50\n2e9 "+datum+"\n1e9 "+datum,":3: frequency"),
            ("# Hz S RI R 50\n1e9 "+datum+"\n0 .7 0 0 .38",":3: expected 9"),
            ("[Version] 2.0",":1: Touchstone"),
            ("# Hz Y RI R 50",":1: unsupported"),
            ("# Hz S RI R 50\n1e9 nan 0 .8 0 .8 0 0 0",":2: non-finite"),
            ("# Hz S DB R 50\n1e9 99999 0 0 0 0 0 0 0",":2:"),
        ]
        for text, msg in variants:
            with self.subTest(msg=msg):
                bad = self.custom("bad.s2p",text)
                p = self.run_cli(HAND/"measured.s2p",bad,HAND/"right.s2p")
                self.assertEqual(p.returncode,2)
                self.assertIn(msg,p.stderr)
                self.assertFalse((self.root/"result").exists())


if __name__ == "__main__":
    unittest.main()
