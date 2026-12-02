import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lumen_rake import ledger


ROOT = Path(__file__).resolve().parents[1]


def profile(v=(0,180), h=(0,), rows=((1,1),), *, edition="IESNA:LM-63-2002",
            factor=1, ballast=1, second=1, kind=1):
    numbers = [1,-1,factor,len(v),len(h),kind,2,0,0,0,ballast,second,12,
               *v,*h,*(sample for row in rows for sample in row)]
    return (edition+"\r\n[TEST] TEST_01\r\nTILT=NONE\r\n"+", ".join(map(str,numbers))+"\r\n").encode()


class Integrals(unittest.TestCase):
    def check_near(self, a, b):
        self.assertTrue(math.isclose(a,b,rel_tol=1e-11,abs_tol=1e-11), (a,b))

    def test_isotropic_total_and_caps(self):
        raw = profile((0,8,97,180),rows=((85,85,85,85),))
        result = ledger(raw,"one.ies",[0,17,90,127,180])
        self.check_near(result["total_flux_lm"],4*math.pi*85)
        for zone in result["zones"]:
            a,b = (math.radians(zone[k]) for k in ("from_deg","to_deg"))
            self.check_near(zone["flux_lm"],math.tau*85*(math.cos(a)-math.cos(b)))
        self.assertEqual(result["symmetry"],"axisymmetric")
        self.check_near(sum(z["percent_fixture"] for z in result["zones"]),100)

    def test_linear_theta_field_has_known_first_moment(self):
        # I(theta) = 1 + 3 theta (theta in radians).
        v = (0,7,130,180)
        raw = profile(v, rows=([1+3*math.radians(x) for x in v],))
        result = ledger(raw,"moment.ies",[0,90,180])
        self.check_near(result["zones"][0]["flux_lm"],math.tau*(1+3))
        self.check_near(result["total_flux_lm"],math.tau*(2+3*math.pi))

    def test_nonuniform_symmetry_encodings_match_expanded_circle(self):
        # Intensity rises from 1 at C0 to 7 at C30, then falls to 3 at C90.
        # Horizontal mean = (30*(1+7)/2 + 60*(7+3)/2)/90.
        cases = {
            "quarter": ([0,30,90],[1,7,3]),
            "half": ([0,30,90,150,180],[1,7,3,7,1]),
            "full": ([0,30,90,150,180,210,270,330,360],[1,7,3,7,1,7,3,7,1]),
        }
        for name,(h,cd) in cases.items():
            result = ledger(profile(h=h,rows=[(x,x) for x in cd]),"grid",[0,40,180])
            self.assertEqual(result["symmetry"],name)
            self.check_near(result["total_flux_lm"],4*math.pi*420/90)

    def test_legacy_shifted_half_and_open_periodic_seam(self):
        for h,cd,name,mean in [([90,130,270],[1,4,5],"half",(40*2.5+140*4.5)/180),
                               ([0,45,240],[1,7,3],"full",(45*4+195*5+120*2)/360)]:
            result = ledger(profile(h=h, rows=[(x,x) for x in cd]),"legacy",[0,180])
            self.assertEqual(result["symmetry"],name)
            self.check_near(result["total_flux_lm"],4*math.pi*mean)
            if name == "full":
                self.assertIn("periodically",result["warnings"][0])

    def test_cropped_hemisphere_and_crossing_zones(self):
        for v,dark in [((0,90),2),((90,180),0)]:
            result = ledger(profile(v=v),"half.ies",[0,80,100,180])
            self.check_near(result["total_flux_lm"],math.tau)
            self.assertEqual(result["zones"][dark]["flux_lm"],0)
            self.check_near(result["zones"][1]["flux_lm"],math.tau*math.cos(math.radians(80)))
            self.assertIn("Nonzero horizon",result["warnings"][1])

    def test_metadata_factors_and_editions(self):
        for edition,scale in [("IESNA91",1.5),("IESNA95",3),("IESNA:LM-63-1995",3),
                              ("IESNA:LM-63-2002",3),("IES:LM-63-2019",3)]:
            result = ledger(profile(edition=edition, factor=6, ballast=.5,second=.5),"scaling",[0,180])
            self.check_near(result["total_flux_lm"],4*math.pi*scale)
            self.assertEqual(result["metadata"]["TEST"],"TEST_01")
            self.assertEqual(result["factors"]["effective_multiplier"],scale)

    def test_zero_web(self):
        result = ledger(profile(rows=[[0,0]]),"black",[0,180])
        self.assertEqual(result["total_flux_lm"],0)
        self.assertIsNone(result["zones"][0]["percent_fixture"])
        self.assertTrue(result["warnings"])

    def test_malformed_inputs(self):
        raw = profile()
        for bad in [raw.replace(b"TILT=NONE",b"TILT=external.tlt"),profile(kind=2),profile(h=[1]),
                    profile(h=[0,80],rows=[[1,1],[1,1]]),profile(v=[45,180]),
                    profile(v=[0,45,45,180],rows=[[1]*4]),profile(rows=[[1,-1]]),
                    profile(rows=[[1,float("nan")]]),raw+b" 5",profile(rows=[[1]]),
                    raw.replace(b", 2, 1, 1,", b", 2.5, 1, 1,"),b"IESNA91\n",b"other\n"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ledger(bad,"bad",[0,180])
        for bounds in [[0,90],[0,90,90,180],[0,float('nan'),180]]:
            with self.assertRaises(ValueError):
                ledger(raw,"bad zones",bounds)

    def test_cli_recovery_and_saved_json(self):
        with tempfile.TemporaryDirectory() as d:
            f,o = Path(d)/"input.ies", Path(d)/"flux.json"
            command = [sys.executable,ROOT/"lumen_rake.py",f,"--zones","0,90,180","--format","json","-o",o]
            o.write_text("previous")
            f.write_bytes(profile(kind=2))
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(failed.returncode,2)
            self.assertIn("Type C",failed.stderr)
            self.assertEqual(o.read_text(),"previous")
            f.write_bytes(profile())
            subprocess.run(command, check=True)
            result = json.loads(o.read_text())
            self.check_near(result["total_flux_lm"],4*math.pi)
            self.assertEqual(subprocess.run(command[:-1]+[f],capture_output=True).returncode,2)
            self.assertEqual(f.read_bytes(),profile())
