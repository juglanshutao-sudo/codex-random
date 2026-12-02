"""Independent symmetric-geometry and angle-window checks."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mechanism import Model, read_job

ROOT = Path(__file__).resolve().parents[1]


class Limits(unittest.TestCase):
    def test_short_link_cli_regression(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"out"
            run = subprocess.run([sys.executable,str(ROOT/"linkage.py"),
                                  str(ROOT/"examples/short-link.json"),"--out",str(dest)],
                                 capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            with (dest/"frames.csv").open() as f:
                rows = list(csv.DictReader(f))
        self.assertEqual([r["status"] for r in rows],["indeterminate","regular","impossible"])
        for index in (0,2):
            for field in ("bx","by","px","py","transmission_deg","closure_error","segment"):
                self.assertEqual(rows[index][field],"")
        r = rows[1]
        for x,y in ((1.,0.),(float(r["ax"]),float(r["ay"]))):
            relative = abs(math.hypot(float(r["bx"])-x,float(r["by"])-y)/1e-9-1)
            self.assertLess(relative,2e-7)
        theta = math.radians(5e-8)
        expected = math.degrees(2*math.asin(math.sin(theta/2)/1e-9))
        self.assertAlmostEqual(float(r["transmission_deg"]),expected,places=11)

    def test_windows_for_translated_crank(self):
        model = Model("Parallel","mm",4,1,4,1,(2, .5),"open")
        for floor,expected in [(0,[(0,360)]),(30,[(30,150),(210,330)]),
                               (90,[(90,90),(270,270)])]:
            windows = model.operating_windows(floor)
            self.assertEqual(len(windows),len(expected))
            for w,(a,b) in zip(windows,expected):
                self.assertAlmostEqual(w["from_deg"],a)
                self.assertAlmostEqual(w["to_deg"],b)
                self.assertTrue(w["include_from"] and w["include_to"])

    def test_limit_windows_with_zero_length_interval_and_open_ends(self):
        single = Model("Single","mm",4,1,2,1,(0,0),"open")
        self.assertEqual([w["from_deg"] for w in single.operating_windows(0)],[0,360])
        self.assertEqual(single.operating_windows(10),[])
        rhombus = Model("Rhombus","mm",2,2,3,3,(0,0),"open")
        w, = rhombus.operating_windows(0)
        self.assertEqual((w["from_deg"],w["to_deg"]),(0,360))
        self.assertFalse(w["include_from"] or w["include_to"])

    def test_lift_windows_from_edge_lengths(self):
        cfg = json.loads((ROOT/"examples/lift-guide.json").read_text())
        model,_ = read_job(cfg)
        for floor in (0,25,40,59,75,90):
            windows = model.operating_windows(floor)
            for degree in range(360):
                theta = math.radians(degree)
                d2 = 100**2 + 45**2 - 2*100*45*math.cos(theta)
                cosine = (72**2+52**2-d2)/(2*72*52)
                acceptable = abs(cosine) <= math.cos(math.radians(floor)) + 1e-14
                actual = any(w["from_deg"] <= degree <= w["to_deg"] for w in windows)
                self.assertEqual(actual,acceptable,(degree,floor))

    def test_invalid_floor_preserves_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"absent"
            args = [sys.executable,str(ROOT/"linkage.py"),str(ROOT/"examples/lift-guide.json"),
                    "--out",str(dest),"--min-transmission"]
            for arg in ("-1","91","nan"):
                p = subprocess.run([*args,arg],capture_output=True,text=True)
                self.assertEqual(p.returncode,2)
                self.assertFalse(dest.exists())
