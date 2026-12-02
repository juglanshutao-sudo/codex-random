import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from drawing import measurement, schedule, sheet
from facet import exports, proof, verify
from meet_oracle import run
from model import build

ROOT = Path(__file__).resolve().parents[1]


def wedge():
    return json.loads((ROOT/"examples/locked-wedge.json").read_text())


class MeetCuts(unittest.TestCase):
    def test_known_prisms(self):
        self.assertEqual(len(run()),15)

    def test_no_common_vertex(self):
        d = wedge()
        d["tiers"][1]["through_faces"] = ["rough-X","rough+X","F001"]
        with self.assertRaisesRegex(ValueError,"0 live meets"):
            build(d)

    def test_target_lost_mid_tier_does_not_publish(self):
        d = wedge()
        d["tiers"][1]["indices"] = [0,1]
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp)/"bad.json", Path(tmp)/"result"
            src.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"step 3: inactive.*F001"):
                proof(src,dest)
            self.assertFalse(dest.exists())

    def test_invalid_target_shapes(self):
        for target in ("F001",["F001","F001","rough+X"],[{},2,3],["F001"]):
            d = wedge()
            d["tiers"][1]["through_faces"] = target
            with self.assertRaisesRegex(ValueError,"three distinct"):
                build(d)

    def test_numerical_display(self):
        for val in (-1e-15,1e-9,0.001,0.03,1e10):
            for digits in (1,2,4,6):
                self.assertNotEqual(float(measurement(val,digits)),0)
        d = dict(title="W"*56, gear=32, blank_mm=[.001]*3, tiers=[])
        r = build(d)
        self.assertIn("0.001  ×  0.001  ×  0.001",sheet(r))
        self.assertIn("1e-09 mm³",sheet(r))
        d["tiers"] = [dict(name="Table",side="crown",angle_deg=0,indices=[0],offset_mm=-1e-6)]
        r=build(d)
        html=schedule(r,sheet(r))
        self.assertIn(">-1e-06<",html)
        self.assertIn(">4.99e-10<",html)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"tiny.json"
            source.write_text(json.dumps(d))
            cli = subprocess.run([sys.executable,str(ROOT/"facet.py"),"proof",str(source),str(Path(tmp)/"proof")],
                                 capture_output=True,text=True,check=True)
            self.assertIn("4.99e-10 mm³",cli.stdout)

    def test_original_bundle_compatibility(self):
        # Archived V1 release fingerprints, including its original drawing.
        design=json.loads((ROOT/"examples/undercut.json").read_text())
        r=build(design)
        r["format"]="facet-ledger/1"
        with tempfile.TemporaryDirectory() as tmp:
            for name,content in exports(design,r).items():
                (Path(tmp)/name).write_bytes(content.encode())
            self.assertEqual(hashlib.sha256((Path(tmp)/"sheet.svg").read_bytes()).hexdigest(),
                             "a7919269ecaed0873cef1e9f98248d5642a957d3a5bcff0dbbc58321f02cb9b2")
            self.assertEqual(verify(Path(tmp))["format"],"facet-ledger/1")
