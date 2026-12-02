"""Exercise normal CLI, proof without sources, and physical sheet geometry."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import fitz
import numpy as np
from PIL import Image
from proof import render

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "edge.py"), *map(str,args)],
                          capture_output=True, text=True)


class ForeEdge(unittest.TestCase):
    def test_ray_integrals_without_inputs(self):
        # Pure red on every cut face and pure blue on every recto.
        # Each leaf has 0.5 mm thickness, 1.5 mm nominal paint depth.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            m=dict(format="fore-edge/1",length_mm=20, thickness_mm=.5, ledge_mm=1.5,
                   leaves=8,samples=100,face_rows=3,tip_rows=2)
            (p/"geometry.json").write_text(json.dumps(m))
            Image.new("RGB",(100,24),"blue").save(p/"face.png")
            Image.new("RGB",(100,16),"red").save(p/"tip.png")
            self.assertEqual(render(p,0).getextrema(),((255,255),(0,0),(0,0)))
            eye=45
            for run,expected in [(0,(255,0,0)),(.5,(127.5,0,127.5)),
                                 (1.5,(63.75,0,191.25)),(2.0,(100.4,48,196.6))]:
                fan=float(np.degrees(np.arctan(run/.5)))
                measured=np.array(render(p,fan,eye)).mean(axis=(0,1))
                self.assertTrue(np.max(abs(measured-expected))<.7,(run,measured,expected))
            # Replace the innermost third with green. The outer 0.5 mm stays blue.
            a=np.array(Image.open(p/"face.png")); a[::3]=[0,255,0]
            Image.fromarray(a).save(p/"face.png")
            partial=np.array(render(p,45,45)).mean(axis=(0,1))
            self.assertEqual(partial[1],0)
            self.assertGreater(np.array(render(p,72,45)).mean(axis=(0,1))[1],20)

    def test_caliper_corners_and_bad_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            pack=parent/"press"
            self.assertEqual(cli("make",ROOT/"samples/gilt.ppm",ROOT/"samples/beacon.ppm",pack,
                                 "--leaves","4","--thickness",".2","--fan","45","--length","160").returncode,0)
            # Long-edge strips need an adjacent inspection page. Regression for the alternate layout.
            with fitz.open(pack/"workshop.pdf") as pdf:
                self.assertEqual(len(pdf),3)
                self.assertIn("Inspection",pdf[-1].get_text())
            out=parent/"measure"
            result=cli("calibrate",pack,out,"--block-mm",".8","--run-mm",".6","--error-mm",".12")
            self.assertEqual(result.returncode,0,result.stderr)
            rows=json.loads((out/"measurements.json").read_text())["scenarios"]
            self.assertEqual(len(list(out.glob("*.png"))),5)
            self.assertAlmostEqual(rows[0]["fan_deg"],45)
            self.assertAlmostEqual(rows[0]["cut_tip_percent"],50)
            self.assertAlmostEqual(rows[0]["bare_stock_percent"],0)
            self.assertLess(rows[3]["fan_deg"],45)
            self.assertGreater(rows[2]["bare_stock_percent"],0)
            self.assertGreater(rows[1]["covered_paint_mm"],0)
            g=pack/"geometry.json"; meta=json.loads(g.read_text())
            meta["length_mm"]=0;g.write_text(json.dumps(meta))
            bad=parent/"bad.png"; result=cli("proof",pack,bad,"--fan","0")
            self.assertEqual(result.returncode,2)
            self.assertIn("length_mm",result.stderr)
            self.assertNotIn("Traceback",result.stderr)
            self.assertFalse(bad.exists())

    def test_cli_pack_and_sheet_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"press"
            args=["make",ROOT/"samples/gilt.ppm",ROOT/"samples/beacon.ppm",out,"--leaves","7"]
            self.assertEqual(cli(*args).returncode,0)
            self.assertNotEqual(cli(*args).returncode,0)
            with fitz.open(out/"workshop.pdf") as doc:
                self.assertEqual(len(doc),3)
                self.assertIn("Leaves 007 to 007",doc[-1].get_text())
                entries=doc[1].get_image_info()
                mm=72/25.4
                actual=[(round((i["bbox"][2]-i["bbox"][0])/mm,3),
                         round((i["bbox"][3]-i["bbox"][1])/mm,3)) for i in entries]
                self.assertIn((78.,.22),actual)
                self.assertIn((78.,.545),actual)
            reopen=Path(tmp)/"reopen.png"
            self.assertEqual(cli("proof",out,reopen,"--fan","68").returncode,0)
            self.assertEqual(reopen.read_bytes(),(out/"fanned-proof.png").read_bytes())
            self.assertNotEqual(cli("proof",out,Path(tmp)/"bad.png","--fan","nan").returncode,0)
            invalid=Path(tmp)/"invalid"
            self.assertNotEqual(cli("make",*args[1:3],invalid,"--thickness","-0.5").returncode,0)
            self.assertFalse(invalid.exists())


if __name__=="__main__":
    unittest.main(verbosity=2)
