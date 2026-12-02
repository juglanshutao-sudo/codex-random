"""Independent numerical, CLI and PDF checks for the worked scene."""
import copy
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz

from model import DesignError, PAPERS, preflight
from geometry import rail_layout

HERE=Path(__file__).resolve().parent
EXAMPLE=HERE/"examples/gull-point.json"
SCENE=json.loads(EXAMPLE.read_text())
PT=72/25.4


def run_cli(*args):
    return subprocess.run([sys.executable,"-B",str(HERE/"folio.py"),*map(str,args)],
                          text=True,capture_output=True)


def has_rect(drawings,w,h):
    return any(abs(p["rect"].width/PT-w)<0.025 and abs(p["rect"].height/PT-h)<0.025
               for p in drawings if p["type"]=="s")


class GeometryTests(unittest.TestCase):
    def test_unequal_gap_and_fold_allowance(self):
        f,web,scores,total=rail_layout([12,15,17],6,5)
        self.assertEqual(len(f),4)
        self.assertEqual(len(scores),13)
        for i,(a,b) in enumerate(web):
            self.assertAlmostEqual(2*math.sqrt(((b-a)/2)**2-6**2),[12,15,17][i])
        self.assertAlmostEqual(total,40+math.sqrt(12**2+12**2)+math.sqrt(15**2+12**2)+math.sqrt(17**2+12**2))

    def test_minimum_border_and_crossed_cut(self):
        s=copy.deepcopy(SCENE)
        s["layers"][0]["hole"]=[[26,300],[800,300],[800,700],[26,700]]
        with self.assertRaisesRegex(DesignError,"glue fin"):
            preflight(s,"A4")
        s["layers"][0]["hole"]=[[220,200],[780,800],[780,200],[220,800]]
        with self.assertRaisesRegex(DesignError,"intersects"):
            preflight(s,"A4")

    def test_paper_envelope_and_missing_target(self):
        s=copy.deepcopy(SCENE); s["gaps_mm"]=[80,80,80]
        with self.assertRaisesRegex(DesignError,"envelope"): preflight(s,"Letter")
        s=copy.deepcopy(SCENE); s["layers"][1]["targets"][0]["box"]=[475,470,525,530]
        with self.assertRaisesRegex(DesignError,"cutout"): preflight(s,"A4")

    def test_occluded_and_off_axis(self):
        s=copy.deepcopy(SCENE)
        s["layers"][0]["hole"]=[[300,300],[700,300],[700,700],[300,700]]
        # Target on the opaque backing. With a 40 mm eye distance, the viewing cone
        # can also extend beyond the fixed-size solid rear card.
        s["layers"]=[s["layers"][0],s["layers"][-1]]
        s["gaps_mm"]=[40];s["eye_distance_mm"]=40;s["eye_travel_mm"]=36
        s["layers"][-1]["targets"]=[dict(name="left sample",box=[80,490,90,510])]
        views=preflight(s,"A4")["views"]
        self.assertEqual([x["targets"][0]["visible_pct"] for x in views],[0,0,100])
        self.assertGreater(views[0]["light_leak_pct"],0)
        self.assertEqual(views[1]["light_leak_pct"],0)

    def test_one_ray_strict_boundary(self):
        fixture = HERE/"examples/sliver.json"
        scene = json.loads(fixture.read_text())
        result = preflight(scene,"A4")
        for view in result["views"]:
            self.assertEqual((view["leaked_rays"],view["aperture_rays"]),(1,29990))
            self.assertAlmostEqual(view["light_leak_pct"],100/29990)
        with TemporaryDirectory() as td:
            out = Path(td)/"kit"
            attempt = run_cli("build",fixture,"--out",out,"--strict")
            self.assertEqual(attempt.returncode,2)
            self.assertIn("1/29990",attempt.stdout)
            self.assertFalse(out.exists())
        scene["layers"][0]["hole"][3][0] = 950
        repaired = preflight(scene,"A4")
        self.assertEqual(repaired["warnings"],[])
        self.assertTrue(all(v["leaked_rays"]==0 for v in repaired["views"]))

    def test_target_threshold_single_sample(self):
        s=json.loads((HERE/"examples/sliver.json").read_text())
        s["layers"][1]["targets"]=[dict(name="signal",box=[300,300,610,610])]
        # 7 columns are fully hidden; the step clips 23 or 24 points in column 8.
        for step,count,warn in [(527,721,False),(536,720,True)]:
            s["layers"][0]["hole"]=[[392,200],[850,200],[850,800],[383,800],[383,step],[392,step]]
            report=preflight(s,"A4")
            target=report["views"][1]["targets"][0]
            self.assertEqual((target["visible_samples"],target["paper_samples"]),(count,961))
            self.assertEqual(bool(report["warnings"]),warn)

    def test_frame_report(self):
        r=preflight(SCENE,"Letter")
        self.assertEqual(r["warnings"],[])
        self.assertAlmostEqual(r["frames"][0]["left_mm"],14.85)
        self.assertEqual(r["open_width_mm"],162)


class PrintTests(unittest.TestCase):
    def test_both_papers_and_registered_geometry(self):
        with TemporaryDirectory() as td:
            for paper,(pw,ph) in PAPERS.items():
                out=Path(td)/paper
                res=run_cli("build",EXAMPLE,"--paper",paper,"--strict","--out",out)
                self.assertEqual(res.returncode,0,res.stderr)
                self.assertGreater((out/"assembly.png").stat().st_size,5000)
                report=json.loads((out/"sightlines.json").read_text())
                with fitz.open(out/"print-kit.pdf") as doc:
                    self.assertEqual(len(doc),8)
                    for i,page in enumerate(doc):
                        self.assertAlmostEqual(page.rect.width/PT,pw,places=3)
                        self.assertAlmostEqual(page.rect.height/PT,ph,places=3)
                        drawings=page.get_drawings()
                        self.assertTrue(has_rect(drawings,50,0),f"page {i+1}: scale bar")
                        if i in (1,2,3,4):
                            self.assertTrue(has_rect(drawings,150,104))
                            self.assertIn(SCENE["layers"][i-1]["name"],page.get_text())
                        elif i in (5,6):
                            flat=report["rail_flat_mm"]
                            self.assertTrue(has_rect(drawings,flat,104))
                            scores=[p for p in drawings if p["type"]=="s" and
                                    p["rect"].width<.01 and abs(p["rect"].height/PT-104)<.01]
                            self.assertEqual(len(scores),13)
                            coords=[(p["rect"].x0/PT-(pw-flat)/2) for p in scores]
                            for measured,expected in zip(coords,report["scores"]):
                                self.assertAlmostEqual(measured,expected["at_mm"],places=3)
                            if i==5: left_dashes=[p["dashes"] for p in scores]
                            else: self.assertTrue(all(a != b["dashes"] for a,b in zip(left_dashes,scores)))
                        elif i==7:
                            self.assertIn("Paired station gauges",page.get_text())
                            self.assertTrue(has_rect(drawings,60,18))
                            for y in (63,101):
                                marks=[p["rect"].x0/PT for p in drawings if p["type"]=="s" and
                                       abs(p["rect"].y0/PT-y)<.01 and abs(p["rect"].height/PT-18)<.01
                                       and p["rect"].width<.01]
                                self.assertEqual(len(marks),4)
                                for x,z in zip(marks,[0,12,27,44]):
                                    self.assertAlmostEqual(x,pw/2-22+z,places=3)
                retry=run_cli("build",EXAMPLE,"--paper",paper,"--out",out)
                self.assertEqual(retry.returncode,0,retry.stderr)
                (out/"assembly.png").write_text("user edit")
                retry=run_cli("build",EXAMPLE,"--paper",paper,"--out",out)
                self.assertEqual(retry.returncode,2)
                self.assertEqual((out/"assembly.png").read_text(),"user edit")

    def test_changed_spacing_updates_both_gauges(self):
        s=copy.deepcopy(SCENE)
        s["gaps_mm"]=[4.25,21.75,28.5]
        with TemporaryDirectory() as td:
            source=Path(td)/"altered.json"; source.write_text(json.dumps(s))
            out=Path(td)/"kit"
            r=run_cli("build",source,"--out",out)
            self.assertEqual(r.returncode,0,r.stderr)
            with fitz.open(out/"print-kit.pdf") as doc:
                lines=[p["rect"] for p in doc[-1].get_drawings() if p["type"]=="s" and
                       p["rect"].width<.01 and abs(p["rect"].height/PT-18)<.01]
                self.assertEqual(len(lines),8)
                for offset in (0,4):
                    marks=lines[offset:offset+4]
                    measured=[(p.x0-marks[0].x0)/PT for p in marks]
                    for distance,expected in zip(measured,[0,4.25,26,54.5]):
                        self.assertAlmostEqual(distance,expected,places=3)

    def test_invalid_and_warning_exit(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"scene.json"; out=Path(td)/"kit"
            path.write_text('{"bad":')
            self.assertEqual(run_cli("build",path,"--out",out).returncode,2)
            self.assertFalse(out.exists())
            s=copy.deepcopy(SCENE)
            s["layers"][0]["hole"]=[[400,350],[600,350],[600,670],[400,670]]
            path.write_text(json.dumps(s))
            r=run_cli("build",path,"--strict","--out",out)
            self.assertEqual(r.returncode,2); self.assertIn("visible",r.stderr)
            self.assertFalse(out.exists())
            self.assertEqual(run_cli("build",path,"--out",out).returncode,0)
            self.assertTrue(json.loads((out/"sightlines.json").read_text())["warnings"])


if __name__=="__main__":
    unittest.main(verbosity=2)
