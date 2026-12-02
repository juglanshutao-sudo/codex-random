"""Check public command lines with hand-derived calibration and malformed inputs."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.image, self.curve, self.out = (self.base/name for name in ("image.pgm","curve.csv","out"))
        self.curve.write_text("thickness_mm,transmission\n1,0.9\n2,0.5\n3,0.1\n")
        self.image.write_text("P2\n# hand sample\n3 2\n10\n0 3 5\n7 9 10\n")

    def run_plate(self,*args,code=0):
        p = subprocess.run([sys.executable,str(ROOT/"src/litho.py"),str(self.image),str(self.curve),str(self.out),
                            "--width-mm","4","--encoding","linear",*args], capture_output=True,text=True)
        self.assertEqual(p.returncode,code,p.stderr)
        return p

    def top_heights(self):
        b = (self.out/"panel.stl").read_bytes()[84:]
        record = np.dtype([("normal","<f4",3),("p","<f4",(3,3)),("attr","<u2")])
        v = np.frombuffer(b,dtype=record)["p"].reshape(-1,3)
        return {(round(float(x),3),round(float(y),3)):float(z) for x,y,z in v if z>0}

    def test_three_step_geometry_and_clips(self):
        self.run_plate()
        self.assertEqual(self.top_heights(),{(0,2):3,(2,2):2.5,(4,2):2,(0,0):1.5,(2,0):1,(4,0):1})
        d = json.loads((self.out/"report.json").read_text())
        self.assertEqual([d["clipped_dark"],d["clipped_bright"],d["in_range"]],[1,1,4])

    def test_registered_clip_map(self):
        # Two reachable targets quantize to extreme predicted grey levels.
        self.image.write_text("P2\n3 2\n100\n9 10 12\n88 90 91\n")
        self.run_plate("--z-step-mm","1")
        with Image.open(self.out/"clipping.png") as file:
            self.assertEqual(file.mode,"RGB")
            rgb = np.asarray(file)
        report = json.loads((self.out/"report.json").read_text())
        keys = ["clipped_dark", "in_range", "clipped_bright"]
        colors = report["clipping_map"]["rgb"]
        expected = [[keys[0],keys[1],keys[1]], [keys[1],keys[1],keys[2]]]
        self.assertEqual(rgb.tolist(),[[colors[name] for name in row] for row in expected])
        with Image.open(self.out/"predicted.pgm") as file:
            predicted = np.asarray(file)
        self.assertEqual(predicted[0,0],predicted[0,2])
        self.assertEqual(predicted[1,0],predicted[1,2])
        for key in keys:
            self.assertEqual(np.all(rgb == colors[key],axis=2).sum(),report[key])

    def test_plateau_exact_and_adjacent(self):
        self.curve.write_text("thickness_mm,transmission\n1,0.9\n1.6,0.5\n2,0.5\n3,0.1\n")
        self.run_plate()
        z = self.top_heights()
        for xy, mm in [((2,2),2.5),((4,2),1.6),((0,0),1.3)]:
            self.assertAlmostEqual(z[xy],mm,places=5)

    def test_16bit_p5_and_references(self):
        self.image.write_bytes(b"P5\n2 2\n1000\n"+np.array([900,500,300,100],dtype=">u2").tobytes())
        self.run_plate()
        self.assertEqual(self.top_heights(),{(0,4):1,(4,4):2,(0,0):2.5,(4,0):3})

    def test_binary_whitespace_is_a_pixel(self):
        self.image.write_bytes(b"P5\n2 2\n255\r"+bytes([10,32,35,255]))
        self.run_plate()
        self.assertEqual(len(self.top_heights()),4)

    def test_layer_rounding_and_clipped_dark(self):
        self.run_plate("--z-step-mm","0.8")
        z = self.top_heights()
        self.assertAlmostEqual(max(z.values()),2.4,places=5)
        self.assertAlmostEqual(min(z.values()),1.6,places=5)
        self.assertEqual(len(set(z.values())),2)

    def test_flat_and_increasing_profiles_fail_atomically(self):
        for responses in [(0.5,0.5),(0.5,0.7)]:
            self.curve.write_text(f"thickness_mm,transmission\n1,{responses[0]}\n2,{responses[1]}\n")
            self.run_plate(code=2)
            self.assertFalse(self.out.exists())

    def test_bad_inputs(self):
        for data in [b"P5\n2 2\n255\nX",b"P2\n2 2\n1\n0 0 1 2",b"P2\n2 2\n1\n0 0 1 1 1"]:
            self.image.write_bytes(data)
            self.run_plate(code=2)
            self.assertFalse(self.out.exists())

    def test_retry_preserves_plate(self):
        self.run_plate()
        before = (self.out/"panel.stl").read_bytes()
        self.run_plate("--width-mm","20",code=2)
        self.assertEqual(before,(self.out/"panel.stl").read_bytes())

    def test_meter_normalization(self):
        cmd = [sys.executable,str(ROOT/"src/profile.py"),str(ROOT/"examples/synthetic-readings.csv"),"--dark","20","--open","1020"]
        p = subprocess.run(cmd,capture_output=True,text=True,check=True)
        actual = [[float(x) for x in row] for row in list(csv.reader(p.stdout.splitlines()))[1:]]
        with (ROOT/"examples/illustrative.csv").open() as f:
            expected = [[float(x) for x in row] for row in list(csv.reader(f))[1:]]
        self.assertEqual(actual,expected)
        q = subprocess.run(cmd+["--open","1"],capture_output=True,text=True)
        self.assertEqual((q.returncode,q.stdout),(2,""))
        self.assertIn("open-light",q.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
