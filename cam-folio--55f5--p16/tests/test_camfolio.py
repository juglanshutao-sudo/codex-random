import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from camfolio import sample, summarize
from geometry import contact
from motion import Segment, read_design, design
from study import run, full_cycle
from v0_probe import run as normal_probe

ROOT = Path(__file__).resolve().parents[1]
NOMINAL = ROOT/"examples/index-wheel.json"
RISK = ROOT/"examples/short-stroke.json"


class CamTests(unittest.TestCase):
    def test_tangency_controls(self):
        self.assertLess(normal_probe()["worst_tangent_projection_mm"], 1e-8)

    def test_constant_radius(self):
        for deg in (0, 36, 90, 125, 270, 360):
            c = contact(math.radians(deg), 42, 0, 0, 5)
            self.assertAlmostEqual(math.hypot(c.cam_x,c.cam_y), 37)
            self.assertAlmostEqual(c.curvature,1/42)
            self.assertAlmostEqual(c.offset_factor,37/42)
            self.assertEqual(c.pressure_deg,0)

    def test_jet_signs(self):
        self.assertLess(contact(0,20,0,40,5).curvature,0)
        self.assertGreater(contact(0,20,0,40,5).offset_factor,1)
        self.assertLess(contact(0,20,0,-61,5).offset_factor,0)
        c = contact(.3,20,3,-7,0)
        self.assertEqual((c.pitch_x,c.pitch_y),(c.cam_x,c.cam_y))

    def test_law_derivatives(self):
        for law in ("harmonic","cycloidal","345","4567"):
            seg = Segment(law,0,83,4,13)
            eps = 1e-5
            for u in (.1,.32,.76):
                before,after = seg.evaluate(u-eps),seg.evaluate(u+eps)
                for i,d in enumerate(seg.evaluate(u)[1:]):
                    numeric = (after[i]-before[i])/(2*eps*math.radians(83))
                    self.assertAlmostEqual(numeric,d,delta=3e-6)
            self.assertEqual(seg.evaluate(0)[1],0)
            self.assertEqual(seg.evaluate(1)[:2],(13,0))

    def test_known_midpoint(self):
        seg = Segment("cycloidal", 0, 120, 0, 40)
        s,v,a,j = seg.evaluate(.5)
        c = contact(math.pi/3,60+s,v,a,10)
        self.assertAlmostEqual(s,20)
        self.assertAlmostEqual(c.pressure_deg,math.degrees(math.atan(1.5/math.pi)))
        self.assertAlmostEqual(j,-40*math.tau**2/(2*math.pi/3)**3)

    def test_rpm_and_orientation(self):
        obj = json.loads(NOMINAL.read_text())
        slow = sample(design(obj),3)
        obj["rpm"] *= 2
        fast = sample(design(obj),3)
        for a,b in zip(slow,fast):
            for key in ("cam_x_mm","cam_y_mm","pressure_deg","offset_factor"):
                self.assertEqual(a[key],b[key])
            for field,power in (("velocity_mm_s",1),("acceleration_mm_s2",2),("jerk_mm_s3",3)):
                self.assertAlmostEqual(b[field],a[field]*2**power)
            t = math.radians(a["angle_deg"])
            self.assertAlmostEqual(-math.sin(t)*a["pitch_x_mm"]+math.cos(t)*a["pitch_y_mm"],0)

    def test_joins(self):
        spec = read_design(RISK)
        rows = sample(spec,2)
        report = summarize(spec,rows,2)
        self.assertTrue(report["transitions"][0]["acceleration_jump"])
        self.assertGreater(report["rows_at_local_offset_risk"],0)
        left,right = [r for r in rows if r["angle_deg"] == 25]
        self.assertTrue(left["local_offset_risk"])
        self.assertFalse(right["local_offset_risk"])
        self.assertEqual(left["cam_x_mm"],right["cam_x_mm"])

    def test_validation(self):
        for key,val in (("base_radius_mm",0),("roller_radius_mm",-1),("rpm",True),
                        ("pressure_limit_deg",math.nan),("segments",[]),("unexpected",1)):
            obj = json.loads(NOMINAL.read_text())
            obj[key] = val
            with self.subTest(field=key), self.assertRaises(ValueError):
                design(obj)
        obj = json.loads(NOMINAL.read_text())
        obj["segments"][-1]["span_deg"] -= 1
        with self.assertRaisesRegex(ValueError,"360"):
            design(obj)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"run"
            argv = [sys.executable,"-B",str(ROOT/"camfolio.py"),str(RISK),
                    "--out",str(out),"--step","2","--fail-on-risk"]
            cli = subprocess.run(argv,capture_output=True,text=True)
            self.assertEqual(cli.returncode,3,cli.stderr)
            report = json.loads((out/"report.json").read_text())
            with (out/"samples.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows),report["sampling"]["rows"])
            root = ET.parse(out/"profile.svg").getroot()
            _,_,w,h = map(float,root.attrib["viewBox"].split())
            self.assertEqual((float(root.attrib["width"][:-2]),float(root.attrib["height"][:-2])),(w,h))
            self.assertTrue(root.attrib["width"].endswith("mm"))
            parts = root[1].attrib["d"].split()
            self.assertEqual(parts[-1],"Z")
            unique = [r for r in rows if r["side"] != "left"]
            self.assertEqual(len(parts),3*len(unique)+1)
            for i,r in enumerate(unique):
                self.assertAlmostEqual(float(parts[i*3+1]),float(r["cam_x_mm"]),places=8)
                self.assertAlmostEqual(float(parts[i*3+2]),-float(r["cam_y_mm"]),places=8)
            for key in ("lift_mm","cam_x_mm","cam_y_mm"):
                self.assertAlmostEqual(float(rows[0][key]),float(rows[-1][key]))
            self.assertEqual(subprocess.run(argv,capture_output=True).returncode,2)

    def test_full_registered_cycles(self):
        rows, _ = run()
        cycles = [full_cycle(r["law"],r["ratio"],r["span_deg"],r["pressure_deg"])
                  for r in rows if r["method"]=="grid_128"]
        self.assertEqual(len(cycles), 36)
        self.assertEqual(sum(c["rise_rows"] for c in cycles), 4644)
        self.assertEqual(sum(c["total_rows"] for c in cycles), 22272)
        self.assertEqual(max(c["dwell_max_abs_pressure_deg"] for c in cycles),0)

    def test_dwell_threshold(self):
        for base,expected in ((1e-6,True),(1.00000001e-6,False)):
            spec = design(dict(name="threshold",base_radius_mm=base,roller_radius_mm=1e6,
                               rpm=1,pressure_limit_deg=90,
                               segments=[dict(law="dwell",span_deg=360,end_mm=0)]))
            for r in sample(spec,30):
                self.assertEqual(r["offset_factor"],base/(1e6+base))
                self.assertAlmostEqual(math.hypot(r["cam_x_mm"],r["cam_y_mm"]),base,delta=1e-20)
                self.assertEqual(r["local_offset_risk"],expected)

    def test_registered_experiment(self):
        rows, decisions = run()
        self.assertEqual(len(rows),144)
        self.assertEqual(len({(r["ratio"],r["law"],r["span_deg"]) for r in rows}),36)
        self.assertEqual(decisions["H1"]["qualifying"],14)
        self.assertTrue(decisions["H2"]["accepted"])
        self.assertTrue(decisions["H3"]["accepted"])


if __name__ == "__main__":
    unittest.main()
