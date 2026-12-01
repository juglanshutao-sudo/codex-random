import csv
from dataclasses import replace
from fractions import Fraction as F
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from pooling import PlanError, Yarn, compare, fabric, from_right, load, parse, solve

ROOT = Path(__file__).resolve().parent
REAL = ROOT / "examples" / "purple-green.json"
FLAT = ROOT / "examples" / "heather.json"


class PoolingTests(unittest.TestCase):
    def test_empirical_purple_green_repeat(self):
        j = parse(load(REAL))
        p,g,u = solve(j)
        self.assertEqual((p["width"],p["ranking"][0]["nominal"]), (136,"1"))
        self.assertEqual(g[0],g[-1])
        self.assertFalse(any(split for row in g for _,split in row))
        self.assertEqual(u,{})
        j = replace(j,rows=4,low=135,high=137)
        self.assertEqual({a["width"]:F(a["nominal"]) for a in solve(j)[0]["ranking"]},
                         {135:F(393,405),136:F(1),137:F(399,411)})

    def test_literal_half_tick_tape_oracle(self):
        rng = random.Random(713)
        for _ in range(160):
            j = parse(load(FLAT))
            lengths = [rng.randint(1,7) for _ in range(5)]
            colours = "HFMCH"   # same colour meets at seam
            runs = tuple((c,F(n,10)) for c,n in zip(colours,lengths))
            tape = "".join(c*(2*n) for c,n in zip(colours,lengths))
            step,turn,offset = rng.randint(1,60),rng.randint(0,12),rng.randint(0,180)
            j = replace(j,runs=runs,use=F(step,10),turn=F(turn,10),offset=F(offset,10),
                        mode=rng.choice(("round","flat")),first_from=rng.choice(("left","right")),rows=6)
            width = rng.randint(2,8)
            actual = fabric(j,Yarn(j,j.use),width,True)
            for r, row in enumerate(actual):
                for x, cell in enumerate(row):
                    right = (j.first_from=="right") ^ (j.mode=="flat" and bool(r%2))
                    idx = width-1-x if right else x
                    start = 2*(offset+r*(width*step+turn)+idx*step)
                    sample = [tape[i%len(tape)] for i in range(start,start+2*step)]
                    self.assertEqual(cell,(sample[step],len(set(sample))>1))

    def test_sign_and_seam(self):
        j = parse(load(FLAT))
        g = ["ABC","CAB","BCA"]
        for mode in ("flat","round"):
            self.assertEqual(compare(g,replace(j,mode=mode,rows=3,shift=1),3),F(1))
            self.assertEqual(compare(g,replace(j,mode=mode,rows=3,shift=-1),3),F(0))
        self.assertEqual(compare(["ABC","XAB"],replace(j,shift=1,mode="flat",rows=2),3),1)
        self.assertEqual(compare(["ABC","XAB"],replace(j,shift=1,mode="round",rows=2),3),F(2,3))

    def test_finite_scenarios_and_rank(self):
        j=parse(load(FLAT))
        result,grid,variants=solve(j)
        self.assertEqual(result["width"],37)
        self.assertEqual(sum(s for row in grid for _,s in row),132)
        self.assertEqual(sum(any(g[r][c]!=k for g in variants.values()) for r,row in enumerate(grid)
                             for c,(k,_) in enumerate(row)),760)
        self.assertEqual(result["ranking"],sorted(result["ranking"],
                         key=lambda r:(-F(r["lowest"]),-F(r["nominal"]),r["width"])))

    def test_invalid_input(self):
        for k,v in (("mode","tube"),("variation_pct",100),("rows",True),("widths",[0,40]),
                    ("first_offset",-1),("shift",30),("widths",[2,400])):
            data=load(FLAT)
            data[k]=v
            if k=="widths" and v==[2,400]:
                data["rows"]=200
            with self.subTest(k=k),self.assertRaises(PlanError):
                parse(data)

    def test_cli_roundtrip_exports_and_error_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            def cli(*args):
                return subprocess.run([sys.executable,"-B",str(ROOT/"pooling.py"),*map(str,args)],
                                      cwd=td,text=True,capture_output=True)
            p=Path(td)/"chart.json"
            self.assertEqual(cli("plan",FLAT,"--width",36,"--format","json","-o",p).returncode,0)
            self.assertEqual(cli("open",p).stdout,cli("plan",FLAT,"--width",36).stdout)
            csvrows=list(csv.DictReader(io.StringIO(cli("open",p,"--format","csv").stdout)))
            self.assertEqual(len(csvrows),36*24)
            self.assertEqual(csvrows[0]["stitch_in_work_order"],"36")
            self.assertEqual(csvrows[36]["stitch_in_work_order"],"1")
            svg=ET.fromstring(cli("open",p,"--format","svg").stdout)
            self.assertTrue(svg.tag.endswith("svg"))
            self.assertTrue(svg.findall("{*}g/{*}rect"))
            self.assertEqual(cli("plan",FLAT,"-o",p).returncode,2)
            self.assertEqual(cli("open",p,"-o",p,"--force").returncode,2)
            obj=json.loads(p.read_text())
            obj["result"]["ranking"][0]["width"]=9
            p.write_text(json.dumps(obj))
            self.assertIn("differs",cli("open",p).stderr)
            p.write_text('{"a":1,"a":2}')
            self.assertIn("duplicate",cli("plan",p).stderr)
            p.write_text("not-json")
            self.assertEqual(cli("plan",p).returncode,2)
            self.assertEqual(cli("plan",FLAT,"--width",9).returncode,2)
            self.assertEqual(cli("plan",FLAT,"--format","json","-o",p,"--force").returncode,0)
            self.assertEqual(cli("open",p).returncode,0)


if __name__=="__main__":
    unittest.main()
