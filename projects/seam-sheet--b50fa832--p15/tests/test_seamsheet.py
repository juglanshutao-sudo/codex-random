import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pymupdf as pdf

from seamsheet import MM, FORM, digest, parse_config, recover, run

BASE=Path(__file__).resolve().parents[1]
SAMPLES=BASE/"examples"
CFG=json.loads((SAMPLES/"geometry.json").read_text())
PAIR={"rows":1,"columns":2,"overlap_mm":[10,0]}


class Reconstruction(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.directory=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def pair(self,ink=True):
        path=self.directory/"pair.pdf"
        with pdf.open() as doc:
            for k in range(2):
                p=doc.new_page(width=100*MM,height=80*MM)
                if ink:
                    p.draw_line((0,107),(100*MM,107),width=2)
                p.insert_text((65,71),f"Tile {k+1}")
            doc.save(path)
        return path

    def test_cli_full_geometry_pixels_and_scale(self):
        out=self.directory/"run"
        cmd=[sys.executable,str(BASE/"seamsheet.py"),str(SAMPLES/"shuffled.pdf"),str(SAMPLES/"geometry.json"),str(out)]
        proc=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report=json.loads((out/"report.json").read_text())
        self.assertEqual(report["layout"],[[2,5,8],[4,7,1],[9,6,3]])
        self.assertEqual(report["layouts_scored"],362880)
        with pdf.open(out/"assembled.pdf") as merged, pdf.open(SAMPLES/"organiser-master.pdf") as master:
            p=merged[0]
            self.assertAlmostEqual(p.rect.width/MM,606,places=3)
            self.assertAlmostEqual(p.rect.height/MM,867,places=3)
            self.assertTrue(p.get_xobjects())
            self.assertEqual(p.get_images(),[])
            def gray(page):
                pix=page.get_pixmap(matrix=pdf.Matrix(.5,.5),colorspace=pdf.csGRAY)
                return np.frombuffer(pix.samples,np.uint8)
            diff=np.abs(gray(p).astype(float)-gray(master[0])).mean()
            self.assertLess(diff,.5)
            # Measure visible endpoints independently; do not rely on clipped PDF path extraction.
            clip=pdf.Rect(451*MM,67*MM,560*MM,70.5*MM)
            pix=p.get_pixmap(clip=clip,matrix=pdf.Matrix(4/MM,4/MM),colorspace=pdf.csGRAY)
            ink=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)<190
            x=np.where(ink.any(axis=0))[0]
            length=(x.max()-x.min())/4
            self.assertLessEqual(abs(length-100),.5)
            print(f"full sheet: scale bar {length:.2f} mm; master pixel MAE {diff:.4f}/255")

    def test_missing_confirmation_and_regions(self):
        source=SAMPLES/"missing.pdf"
        diag=run(source,CFG,self.directory/"diag")
        self.assertEqual(diag["layout"],[[2,5,7],[4,None,1],[8,6,3]])
        self.assertEqual(diag["export_status"],"confirm-holes")
        self.assertFalse((self.directory/"diag"/"assembled.pdf").exists())
        r=run(source,CFG,self.directory/"hole",accept_holes=True)
        regs=r["composite"]["regions"]
        self.assertTrue(any(v["page"] is None for v in regs))
        summed=0
        for i,v in enumerate(regs):
            dst=pdf.Rect(v["destination_pt"])
            for o in regs[:i]:
                self.assertTrue((dst & pdf.Rect(o["destination_pt"])).is_empty)
            summed+=dst.get_area()
            if v["page"]:
                src=pdf.Rect(v["source_pt"])
                self.assertAlmostEqual(src.width,dst.width,places=2)
                self.assertAlmostEqual(src.height,dst.height,places=2)
        self.assertAlmostEqual(summed/(MM*MM),606*867,places=1)

    def test_tie_and_audited_lock(self):
        path=self.pair()
        r=run(path,PAIR,self.directory/"tied")
        self.assertEqual(r["issues"],["ambiguous-layout"])
        self.assertEqual(r["runner_up_gap"],0)
        template=json.loads((self.directory/"tied"/"locks-template.json").read_text())
        template["placements"]=[{"row":1,"column":1,"page":2}]
        r=run(path,PAIR,self.directory/"locked",template)
        self.assertEqual(r["layout"],[[2,1]])
        self.assertEqual(r["locks_applied"],template["placements"])
        self.assertEqual(r["export_status"],"written")
        with self.assertRaisesRegex(ValueError,"context"):
            run(path,{**PAIR,"overlap_mm":[8,0]},self.directory/"stale",template)
        template["placements"].append({"row":1,"column":2,"page":2})
        with self.assertRaisesRegex(ValueError,"duplicate"):
            run(path,PAIR,self.directory/"bad",template)

    def test_blank_even_with_all_pages_locked(self):
        path=self.pair(False)
        r=run(path,PAIR,self.directory/"blank")
        self.assertIn("disconnected-evidence",r["issues"])
        locks={"format":FORM,"context":r["context"],"placements":[{"row":1,"column":1,"page":1}]}
        r=run(path,PAIR,self.directory/"blank-locked",locks)
        self.assertEqual(r["export_status"],"withheld")
        self.assertFalse((self.directory/"blank-locked"/"assembled.pdf").exists())

    def test_wrong_map_keeps_conflict_visible(self):
        path=SAMPLES/"shuffled.pdf"
        with pdf.open(path) as doc:
            ctx=json.loads((SAMPLES/"full"/"report.json").read_text())["context"]
            original=[2,5,8,4,7,1,9,6,3]
            original[0],original[4]=original[4],original[0]
            locks={"format":FORM,"context":ctx,"placements":[{"row":i//3+1,"column":i%3+1,"page":p} for i,p in enumerate(original)]}
            r,_=recover(doc,CFG,digest(path.read_bytes()),locks)
            self.assertIn("conflicting-seam",r["issues"])

    def test_raster_and_non_tile_cover(self):
        path=self.directory/"scan.pdf"
        with pdf.open(SAMPLES/"missing.pdf") as src,pdf.open() as scan:
            scan.new_page().insert_text((30,50),"Cover / skip me")
            for p in src:
                t=scan.new_page(width=p.rect.width,height=p.rect.height)
                t.insert_image(t.rect,pixmap=p.get_pixmap(matrix=pdf.Matrix(.9,.9)))
            scan.save(path,deflate=True)
        cfg={**CFG,"pages":list(range(2,10))}
        r=run(path,cfg,self.directory/"scan",accept_holes=True)
        self.assertEqual(r["layout"],[[3,6,8],[5,None,2],[9,7,4]])
        self.assertEqual(r["export_status"],"written")

    def test_invalid_geometry_and_overwrite(self):
        with pdf.open(SAMPLES/"missing.pdf") as src:
            for bad in [{"rows":4},{"pages":[1,1]},{"overlap_mm":[0,0]},{"trim_mm":[200,0,201,0]},
                        {"overlap_mm":[float("nan"),12]},{"typo":True}]:
                with self.subTest(bad=bad),self.assertRaises(ValueError):
                    parse_config({**CFG,**bad},src)
            src[0].set_rotation(90)
            with self.assertRaisesRegex(ValueError,"upright"):
                parse_config(CFG,src)
        with self.assertRaisesRegex(ValueError,"exists"):
            run(SAMPLES/"missing.pdf",CFG,self.directory)


if __name__=="__main__":
    unittest.main()
