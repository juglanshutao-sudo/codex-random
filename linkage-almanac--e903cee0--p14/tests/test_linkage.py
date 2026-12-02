import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from mechanism import Model, read_job, solve
from linkage import summarize

ROOT = Path(__file__).resolve().parents[1]


def linkage(lengths, branch="open"):
    return Model("Bench", "mm", *lengths, (2, .5), branch)


class Geometry(unittest.TestCase):
    def test_parallelogram_smooth_continuation(self):
        m = linkage((4,1,4,1))
        for deg in (-720,-361,-360,-180,-.000001,0,15,91,179.999999,180,180.000001,307,360,721):
            row = m.frame(deg)
            angle = math.radians(deg)
            x, y = math.cos(angle), math.sin(angle)
            for key, want in [("bx",4+x),("by",y),("px",2+x),("py",.5+y)]:
                self.assertAlmostEqual(row[key],want,places=10,msg=(deg,key))
            self.assertEqual(row["status"], "toggle" if deg%180 == 0 else "regular")

    def test_both_roots_against_rocker_angle(self):
        for lengths in [(100,45,72,52),(4,1,3.8,2),(2,4,4,3)]:
            g,a,b,c = lengths
            m,n = (linkage(lengths,branch) for branch in ("open","crossed"))
            for deg in range(-173,180,11):
                theta = math.radians(deg)
                pin = complex(a*math.cos(theta),a*math.sin(theta))
                v = pin - g
                cos_delta = (abs(v)**2+c*c-b*b)/(2*abs(v)*c)
                rows = [m.frame(deg),n.frame(deg)]
                if abs(cos_delta) > 1:
                    self.assertEqual([r["status"] for r in rows],["impossible"]*2)
                    continue
                beta = math.atan2(v.imag,v.real)
                roots = [g+c*complex(math.cos(t),math.sin(t)) for t in
                         (beta+math.acos(cos_delta),beta-math.acos(cos_delta))]
                for r in rows:
                    pt = complex(r["bx"],r["by"])
                    best = min(roots,key=lambda p:abs(p-pt))
                    self.assertLess(abs(best-pt),1e-10)
                    roots.remove(best)
                    angle = math.degrees(math.acos(min(1.,abs((b*b+c*c-abs(v)**2)/(2*b*c)))))
                    self.assertAlmostEqual(r["transmission_deg"],angle,places=9)

    def test_singulars_and_unsampled_gap(self):
        equal = linkage((2,2,3,3))
        self.assertEqual(equal.frame(360)["status"],"indeterminate")
        self.assertIsNone(equal.frame(360)["bx"])
        unequal = linkage((2,2,3,2))
        self.assertEqual(unequal.frame(0)["status"],"impossible")
        m = linkage((100,45,72,52))
        rows = solve(m,[100,180,260,100])
        self.assertEqual([r["segment"] for r in rows],[1,None,2,3])
        self.assertEqual([r["segment"] for r in solve(equal,[-10,10])],[1,2])

    def test_tangency_is_unique_and_scale_independent(self):
        for factor in (1e-11,1,1e90):
            ls = [v*factor for v in (100,45,72,52)]
            m = linkage(ls)
            alpha = math.degrees(math.acos((100**2+45**2-124**2)/(2*100*45)))
            r=m.frame(alpha)
            self.assertEqual(r["status"],"toggle")
            self.assertEqual(r["transmission_deg"],0)
            s=linkage(ls,"crossed").frame(alpha)
            self.assertEqual((r["bx"],r["by"]),(s["bx"],s["by"]))
            self.assertEqual(m.frame(alpha + .001)["status"],"impossible")
            self.assertEqual(m.frame(alpha - .001)["status"],"regular")

    def test_isolated_pose_and_wholly_infeasible(self):
        m=linkage((4,1,2,1))
        self.assertEqual(m.frame(0)["status"],"toggle")
        self.assertEqual(m.frame(.000001)["status"],"impossible")
        bad=linkage((4,1,1,1))
        s=summarize(bad,solve(bad,[0,120,240]))
        self.assertEqual((s["segments"],s["minimum_sampled_transmission"]),(0,None))


class Command(unittest.TestCase):
    def test_public_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"trace"
            p=Path(tmp)/"job.json"
            data=json.loads((ROOT/"examples/lift-guide.json").read_text())
            data.pop("sweep")
            data["angles"]=[100,180,260,100]
            p.write_text(json.dumps(data))
            args=[sys.executable,str(ROOT/"linkage.py"),str(p),"--out",str(dest),"--branch","crossed"]
            result=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            with (dest/"frames.csv").open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([r["segment"] for r in rows],["1","","2","3"])
            svg=ET.parse(dest/"trace.svg")
            self.assertEqual(len(svg.findall(".//*[@data-segment]")),3)
            self.assertEqual(json.loads((dest/"summary.json").read_text())["branch"],"crossed")
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
            p.write_text('{"crank": -1}')
            args[args.index(str(dest))]=str(dest.parent/"invalid")
            bad=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertFalse((dest.parent/"invalid").exists())

    def test_invalid_schedule_and_inputs(self):
        data=json.loads((ROOT/"examples/lift-guide.json").read_text())
        for patch in [{"sweep":{"start":0,"stop":1,"intervals":False}},{"point":[1]},
                      {"ground":0},{"unit":"\x01"},{"crank":float("inf")},{"branch":"both"}]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                read_job({**data,**patch})


if __name__ == "__main__":
    unittest.main()
