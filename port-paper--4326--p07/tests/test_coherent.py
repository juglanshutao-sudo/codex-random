import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from coherent import principal_wave
from portpaper import Point

ROOT=Path(__file__).resolve().parents[1]


class Passivity(unittest.TestCase):
    def check(self, matrix, expected):
        p=Point(1,1,*matrix)
        gain,x,y=principal_wave(p)
        self.assertAlmostEqual(gain,expected)
        self.assertAlmostEqual(abs(x)**2+abs(y)**2,1)
        achieved=math.hypot(abs(p.s11*x+p.s12*y),abs(p.s21*x+p.s22*y))
        self.assertAlmostEqual(achieved,gain)

    def test_coherent_overlap_and_phase(self):
        self.check((.6,.6j,.6,.6j),1.2)
        self.check((0,.1,1,0),1)
        self.check((0,1,1,0),1)
        self.check((0,0,0,0),0)
        self.check((0,2+1j,0,0),math.sqrt(5))

    def test_cli_output_and_bad_tolerance(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"sheet"
            args=[sys.executable,str(ROOT/"portpaper.py"),str(ROOT/"fixtures/thru-100-excerpt.s2p"),
                  str(target),"--passivity-tol"]
            bad=subprocess.run(args+["nan"],capture_output=True)
            self.assertEqual(bad.returncode,2)
            good=subprocess.run(args+["0.001"],capture_output=True)
            self.assertEqual(good.returncode,0,good.stderr)
            data=(target/"passivity.csv").read_text().splitlines()
            self.assertEqual(len(data),102)
            self.assertIn("相干双端激励",(target/"report.md").read_text())
