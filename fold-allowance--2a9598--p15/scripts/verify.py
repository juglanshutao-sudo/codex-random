"""Black-box CLI and independent Poppler extraction of actual source artwork."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
U = 72/25.4
PAIRS = [(16,1),(2,15),(14,3),(4,13),(12,5),(6,11),(10,7),(8,9)]


def read_words(file):
    cmd = subprocess.run(["pdftotext","-bbox",str(file),"-"],capture_output=True,check=True)
    assert not cmd.stderr, cmd.stderr
    pages = ET.fromstring(cmd.stdout).findall(".//{*}page")
    return [[(node.text,float(node.attrib["xMin"])) for node in p.findall(".//{*}word")] for p in pages]


class EndToEnd(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(scratch.cleanup)
        self.work=Path(scratch.name)
        self.src=ROOT/"example/fold-notes.pdf"

    def job(self, fixture="fieldbook", **options):
        job=json.loads((ROOT/f"example/{fixture}.json").read_text())
        job["source"]=str(self.src)
        job.update(options)
        return job

    def run_job(self,job,name="product",succeeds=True):
        jobfile=self.work/"job.json"
        jobfile.write_text(json.dumps(job))
        dst=self.work/name
        run=subprocess.run([sys.executable,"-B",str(ROOT/"booklet.py"),str(jobfile),str(dst)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0 if succeeds else 2,run.stderr)
        return dst if succeeds else run.stderr

    def assert_art(self,path,pairs,steps):
        src=read_words(self.src)
        pages=read_words(path)
        self.assertEqual(len(pages),len(pairs))
        for words,pair,step in zip(pages,pairs,steps):
            found=sorted([(x,k) for k,x in words if k.startswith("Leaf_")])
            self.assertEqual([k for x,k in found],[f"Leaf_{n:02}" for n in pair if n])
            expected=[(n, base*U+sign*step) for n,base,sign in zip(pair,(20.5,148.5),(1,-1)) if n]
            for (x,k),(n,target) in zip(found,expected):
                local=dict(src[n-1])[k]
                self.assertAlmostEqual(x-local,target,delta=.002)

    def test_adobe_all_sides_both_files_and_ruler(self):
        dst=self.run_job(self.job())
        shifts=[0,0,4,4,8,8,12,12]
        for file in ("press.pdf","proof.pdf"):
            self.assert_art(dst/file,PAIRS,shifts)
        for page in read_words(dst/"proof.pdf"):
            self.assertIn("APPLIED",dict(page))
        for page in read_words(dst/"press.pdf"):
            self.assertNotIn("APPLIED",dict(page))
        with pymupdf.open(dst/"proof.pdf") as doc:
            for page,step in zip(doc,shifts):
                lines=[item for d in page.get_drawings() for item in d["items"] if item[0]=="l"]
                horizontal=[(p,q) for _,p,q in lines if abs(p.y-206*U)<.01 and abs(p.y-q.y)<.001]
                self.assertTrue(any(abs((q.x-p.x)/U-50)<.0001 for p,q in horizontal))
                for y,offset in ((7.5,0),(10,step)):
                    xs=sorted(p.x for _,p,q in lines if abs(p.y-y*U)<.01 and abs(q.y-(y+2.5)*U)<.01)
                    self.assertEqual(len(xs),2)
                    for x,target in zip(xs,(84.5*U+offset,212.5*U-offset)):
                        self.assertAlmostEqual(x,target,delta=.002)
        print("Adobe: both PDF files, all 16 placements read by Poppler; offsets in pt",shifts)
        print("Proof geometry: measured 50 mm line and both mirrored registration ticks on all 8 faces.")

    def test_two_signatures_order_blank_and_paper_substitution(self):
        job=self.job("two-saddles")
        pairs=[(None,16),(1,6),(5,2),(3,4),(None,7),(8,13),(12,9),(10,11)]
        dst=self.run_job(job)
        self.assert_art(dst/"press.pdf",pairs,[k*U for k in (0,0,.85,.85,0,0,.16,.16)])
        with (dst/"sheets.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual([float(x["spread_mm"]) for x in rows],[0,0,1.7,1.7,0,0,.32,.32])
        job["signatures"][1]["basis"]["caliper_mm"]=.31
        second=self.run_job(job,"new-stock")
        self.assert_art(second/"press.pdf",pairs,[k*U for k in (0,0,.85,.85,0,0,.31,.31)])
        print("Two signatures: measured edge 0.85 mm, second cover resets; stock 0.16 -> 0.31 mm.")

    def test_single_sheet(self):
        job=self.job(order=[1,2,3,4],signatures=[{"sheets":1,"basis":{"caliper_mm":.65}}])
        dst=self.run_job(job)
        self.assert_art(dst/"press.pdf",[(4,1),(2,3)],[0,0])
        print("Single sheet: high-caliper stock gives 0 pt on both faces.")

    def test_invalid_inputs_no_partial_package(self):
        for changes,key in [
            ({"inner_safe_mm":2},"inner_safe_mm"),({"order":[17]},"源页"),
            ({"signatures":[{"sheets":4,"basis":{"caliper_mm":.1,"spread_pt":2}}]},"三选一"),
            ({"order":[1,2,3,4],"signatures":[{"sheets":1,"basis":{"measured_edge_mm":.2}}]},"单张"),
            ({"trim_mm":[120,170]},"trim_mm"),({"signatures":[]},"至少"),
            ({"order":[1]},"容纳"),({"sheet_mm":[256,175]},"纸")]:
            with self.subTest(changes=changes):
                self.assertIn(key,self.run_job(self.job(**changes),succeeds=False))
                self.assertFalse((self.work/"product").exists())
        print("Eight invalid settings refused before publication, including insufficient gutter.")

    def test_existing_package_preserved(self):
        job=self.job()
        dst=self.run_job(job)
        snapshot={p.name:p.read_bytes() for p in dst.iterdir()}
        self.assertIn("已存在",self.run_job(job,succeeds=False))
        self.assertEqual(snapshot,{p.name:p.read_bytes() for p in dst.iterdir()})


if __name__=="__main__":
    unittest.main(verbosity=2)
