import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from geometry import Mapping
from register import P3, TG, build, read_json, write_json

EX = ROOT/"examples"


class GeometryTests(unittest.TestCase):
    def test_v0_raw_replayed(self):
        raw = json.loads(subprocess.check_output([sys.executable,"-B",ROOT/"evidence/v0_probe.py"]))
        self.assertEqual(raw, read_json(ROOT/"evidence/v0_raw.json"))
        for row in raw:
            source = [600,400]
            _,_,w,h = row["crop"]
            dims = [int(w*row["scale"]),int(h*row["scale"])]
            dest = dims[::-1] if row["clockwise"] else dims
            geom = Mapping.create(dict(source=source,crop=row["crop"],resized=dims,clockwise=row["clockwise"]),
                                  dest, [0,0,*dest])
            self.assertEqual(geom.project(row["source"])[0], row["bbox"])

    def test_eight_orientations_against_independent_pixel_raster(self):
        rng = random.Random(20261202)
        for mirror in (False,True):
            for turn in (0,90,180,270):
                for _ in range(32):
                    x,y = rng.randrange(-1,10),rng.randrange(-1,8)
                    w,h = rng.randrange(1,6),rng.randrange(1,6)
                    raster = [[x <= sx < x+w and y <= sy < y+h for sx in range(2,9)]
                              for sy in range(1,6)]
                    if mirror:
                        raster = [row[::-1] for row in raster]
                    for _ in range(turn//90):
                        raster = list(zip(*raster[::-1]))
                    shifted = [(u+1,v+2) for v,row in enumerate(raster) for u,on in enumerate(row)
                               if on and u+1 < 7 and v+2 < 8]
                    expected = None
                    if shifted:
                        xs,ys=zip(*shifted)
                        expected=[min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1]
                    mapping=Mapping.create(dict(source=[11,8],crop=[2,1,7,5],mirror=mirror,clockwise=turn),
                                           [7,8],[1,2,len(raster[0]),len(raster)])
                    self.assertEqual(mapping.project([x,y,w,h])[0],expected)

    def test_fractional_outward_and_canvas_edges(self):
        mapping=Mapping.create(dict(source=[10,10],resized=[3,5]),[6,6],[-1,1,8,5])
        self.assertEqual(mapping.project([1,1,4,4]),([0,1,3,3],["partial_canvas"]))
        self.assertEqual(mapping.project([9,1,1,1]),(None,["outside_canvas"]))
        self.assertEqual(mapping.project([-1,-1,2,2]),(None,["source_bounds","partial_crop","outside_canvas"]))


class Files(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.man=read_json(EX/"manifest.json")
        self.cfg=read_json(EX/"registration.json")
        self.reg=self.cfg["pages"][0]
        self.reg["alto"]="scan.xml"
        (self.root/"scan.xml").write_bytes((EX/"scan.xml").read_bytes())

    def run_case(self):
        for name,obj in [("man",self.man),("cfg",self.cfg)]:
            write_json(self.root/(name+".json"),obj)
        out=self.root/"output"
        totals=build(self.root/"man.json",self.root/"cfg.json",out)
        report=read_json(out/"report.json")
        return totals,report["pages"][0],out

    def test_tesseract_manifest_and_stable_ids(self):
        totals,item,out=self.run_case()
        self.assertEqual(totals,dict(written=2,omitted=2,pending_lines=0,pending_pages=0))
        self.assertEqual([r["xywh"] for r in item["lines"]],[None,[103,92,21,330],[53,94,21,328],None])
        page=read_json(out/item["file"])
        self.assertEqual(page["@context"],[TG,P3])
        self.assertEqual([a["body"]["value"] for a in page["items"]],
                         ["The ferry dock opened at dawn.","Lanterns shine across the quay."])
        for anno,r in zip(page["items"],item["lines"][1:3]):
            self.assertEqual(anno["target"],self.reg["canvas"]+"#xywh="+",".join(map(str,r["xywh"])))
            self.assertEqual((anno["textGranularity"],anno["motivation"]),("line","supplementing"))
        again=self.root/"rerun"
        build(out/"manifest.json",self.root/"cfg.json",again)
        self.assertEqual((out/item["file"]).read_bytes(),(again/item["file"]).read_bytes())
        self.assertEqual(len(read_json(again/"manifest.json")["items"][0]["annotations"]),1)
        self.cfg["pages"] = []
        write_json(self.root/"cfg.json",self.cfg)
        partial = self.root/"unregistered"
        build(out/"manifest.json",self.root/"cfg.json",partial)
        self.assertNotIn("annotations",read_json(partial/"manifest.json")["items"][0])

    def test_units_mm10_and_inch1200(self):
        for unit in ("mm10","inch1200"):
            with self.subTest(unit=unit):
                path=self.root/"scan.xml"
                tree=ET.parse(EX/"scan.xml")
                tree.find(".//{*}MeasurementUnit").text=unit
                for el in tree.iter():
                    for attr in ("HPOS","VPOS","WIDTH","HEIGHT"):
                        if attr in el.attrib:
                            el.set(attr,str(int(el.get(attr))*2))
                tree.write(path)
                self.reg.update(unit=unit,px_per_unit=["1/2","1/2"])
                totals,item,out=self.run_case()
                self.assertEqual(totals["written"],2)
                self.assertEqual(item["lines"][1]["xywh"],[103,92,21,330])
                out.rename(self.root/unit)

    def test_defer_unsupported_cases(self):
        for field,value in [("page","absent"),("alto","absent.xml"),("source",[3,9]),("clockwise",17),
                            ("unit","inch1200"),("paint",[0,0,2,2]),("image","https://x.org/wrong"),
                            ("crop",[0,0,1001,3]),("warp",True)]:
            with self.subTest(field=field):
                self.cfg["pages"][0]={**self.reg,field:value}
                totals,item,out=self.run_case()
                self.assertEqual(totals["pending_pages"],1)
                self.assertTrue(item["reason"])
                self.assertFalse(any((out/"pages").iterdir()))
                out.rename(self.root/field)

    def test_defer_missing_and_unregistered_canvases(self):
        self.reg["canvas"]+="?missing"
        totals,item,out=self.run_case()
        self.assertEqual(totals["pending_pages"],2)
        self.assertEqual({r["reason"] for r in read_json(out/"report.json")["pages"]},
                         {"missing registration","Canvas absent from Manifest"})

    def test_ambiguous_ids_skip_both(self):
        path=self.root/"scan.xml"
        path.write_text(path.read_text().replace('ID="line_2"','ID="line_1"'))
        totals,item,out=self.run_case()
        self.assertEqual(totals["pending_lines"],2)
        self.assertEqual(totals["written"],0)

    def test_invalid_xml_and_existing_out(self):
        (self.root/"scan.xml").write_text("<")
        totals,item,out=self.run_case()
        self.assertEqual(totals["pending_pages"],1)
        with self.assertRaisesRegex(ValueError,"already exists"):
            self.run_case()

    def test_cli_pending_exit(self):
        proc=subprocess.run([sys.executable,"-B",ROOT/"register.py",EX/"manifest.json",
                             EX/"unsupported.json","--out",self.root/"failure"],capture_output=True)
        self.assertEqual(proc.returncode,3)
        self.assertEqual(json.loads(proc.stdout)["pending_pages"],1)


if __name__=="__main__":
    unittest.main()
