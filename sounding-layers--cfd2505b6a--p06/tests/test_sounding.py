from pathlib import Path
import csv
import gzip
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "sounding.py"
OBS = ROOT / "data/fairbanks-20000101.txt"
HEAD = OBS.read_text().splitlines()[0]

def record(z, t, typ="20", zf=" ", tf=" ", pf=" "):
    return f"{typ}     0  92500{pf}{z:5}{zf}{t:5}{tf}-9999 -9999 -9999 -9999 "

def sounding(rows, hour=0, declared=None):
    n = len(rows) if declared is None else declared
    h = HEAD[:24] + f"{hour:02}" + HEAD[26:32] + f"{n:4}" + HEAD[36:]
    return "\n".join([h,*rows])+"\n"

def run(*args):
    return subprocess.run([sys.executable,str(ENTRY),*map(str,args)], text=True,capture_output=True)

class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "test.txt"

    def analyze(self, text, *args):
        self.path.write_text(text)
        result = run(self.path, "--format", "json", *args)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_01_archive_facts_and_independent_sounds(self):
        self.assertEqual(hashlib.sha256(OBS.read_bytes()).hexdigest(),"cd4420e53a6f19367e337dcc046757b97e0e181c48ae37496df3c4c8631918af")
        a,b = json.loads(run("--format","json").stdout)
        self.assertEqual([(s["numlev"], s["header_line"],len(s["layers"])) for s in (a,b)],[(157,1,12),(176,159,9)])
        for s,lines,depth,rise in [(a,(2,8),437,19.4),(b,(160,162),105,3.4)]:
            l=s["layers"][0]
            self.assertEqual((l["first_line"],l["last_line"]),lines)
            self.assertEqual((l["depth_m"],l["rise_c"],l["surface"]),(depth,rise,True))
        self.assertTrue(all(p["block"]=="nonpressure" for p in a["observations"] if p["type"].startswith("3")))

    def test_02_surface_flat_thresholds_and_no_surface_assumption(self):
        rows=[record(0,-50,"21"),record(100,-45,zf="A"),record(200,-45,tf="B"),record(300,-40)]
        a,b = self.analyze(sounding(rows)+sounding([record(-30,0),record(70,5)],12),"--max-gap",100,"--min-depth",100)
        self.assertEqual([(l["first_line"],l["last_line"],l["end_reason"],l["surface"]) for l in a["layers"]],
                         [(2,3,"isothermal",True),(4,5,"end_of_profile",False)])
        self.assertFalse(b["layers"][0]["surface"])
        self.assertEqual(b["layers"][0]["base_m"],-30)
        self.assertFalse(self.analyze(sounding(rows),"--min-rise",.51)[0]["layers"])

    def test_03_preserve_sentinels_without_bridging(self):
        for var in ("GPH","TEMP"):
            for val,why in [(-9999,"missing_at_source"),(-8888,"removed_by_igra")]:
                middle = record(val,5) if var=="GPH" else record(90,val)
                a,=self.analyze(sounding([record(0,0),middle,record(200,10)]))
                self.assertFalse(a["layers"])
                self.assertEqual(a["gaps"],[{"line":3,"previous_line":2,"reasons":[f"{var}.{why}"]}])
                self.assertEqual(a["observations"][1]["raw"],middle)

    def test_04_gap_reversal_duplicate_restart(self):
        for z, why in [(601,"height_gap"), (90,"height_not_increasing"), (100,"height_not_increasing")]:
            a,=self.analyze(sounding([record(0,0),record(100,10),record(z,20),record(z+30,30)]))
            self.assertEqual([l["depth_m"] for l in a["layers"]],[100,30])
            self.assertEqual(a["gaps"][0]["reasons"],[why])
            self.assertEqual(a["layers"][0]["end_line"],4)

    def test_05_flags_and_nonpressure(self):
        for bad,why in [(record(100,5,tf="X"),"TEMP.unknown_flag[X]"),
                        (record(100,5,zf="Q"),"GPH.unknown_flag[Q]"),
                        (record(100,5,typ="30"),"nonpressure_unexpected_temperature")]:
            a,=self.analyze(sounding([record(0,0),bad,record(200,10)]))
            self.assertEqual(a["gaps"][0]["reasons"],[why])
            self.assertFalse(a["layers"])
        a,=self.analyze(sounding([record(0,0,pf="X"),record(100,10,tf="B")]))
        self.assertEqual(a["observations"][0]["warnings"],["PRESS.unknown_flag[X]"])
        self.assertTrue(a["layers"])

    def test_06_counts_and_bad_inputs(self):
        rows=[record(0,0),record(100,10)]
        for source,detail in [(sounding(rows,declared=3),"只读到 2 层"),(sounding(rows,declared=3)+sounding(rows,12),"只读到 2 层"),
                (sounding(rows,declared=1),"前一头的 NUMLEV"),(sounding(["xxxx"]),"第 2 行"),("", "没有符合")]:
            self.path.write_text(source)
            r=run(self.path)
            self.assertEqual(r.returncode,2)
            self.assertIn(detail,r.stderr)
            self.assertEqual(r.stdout,"")
        for pair in [["--max-gap",0],["--min-rise","nan"],["--min-depth",-1],["--hour",47],["--date","2001-02-29"]]:
            self.assertEqual(run(*pair).returncode,2)

    def test_07_filter_and_compression_csv(self):
        for ending in [".gz",".zip"]:
            path=self.path.with_suffix(ending)
            if ending==".gz":
                path.write_bytes(gzip.compress(OBS.read_bytes()))
            else:
                with zipfile.ZipFile(path,"w") as z: z.write(OBS,"station.txt")
            result=run(path,"--date","2000-01-01","--station","USM00070261","--hour",12,"--format","csv")
            self.assertEqual(result.returncode,0,result.stderr)
            rows=list(csv.DictReader(io.StringIO(result.stdout)))
            self.assertEqual((len(rows),rows[0]["first_line"]),(9,"160"))
        self.assertEqual(run("--station","USM00000000").returncode,2)

    def test_08_plot_preserves_breaks_and_invalid_choices(self):
        import xml.etree.ElementTree as ET
        img=self.path.with_suffix(".svg")
        self.assertEqual(run("--plot",img).returncode,2)
        self.assertFalse(img.exists())
        source=sounding([record(0,0),record(100,10),record(150,-8888),record(200,20),record(300,30)])
        self.analyze(source,"--plot",img)
        root=ET.parse(img).getroot()
        ns={"s":"http://www.w3.org/2000/svg"}
        self.assertEqual(len(root.findall("s:circle",ns)),4)
        lines=[p for p in root.findall("s:path",ns) if p.get("stroke-width")=="3.4"]
        self.assertEqual(len(lines),2)
        self.assertEqual(run(self.path,"--plot",img,"--plot-top",-999).returncode,2)
        self.assertEqual(run(self.path,"--plot",self.path).returncode,2)
        self.assertEqual(self.path.read_text(),source)

    def test_09_source_identity_and_atomic_plot(self):
        import os
        import hashlib
        self.path.write_bytes(OBS.read_bytes())
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        output = self.path.with_name("old-plot.svg")
        os.link(self.path, output)
        self.assertEqual(run(self.path, "--plot", output, "--hour", 0).returncode, 2)
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), digest)
        output.unlink()
        output.write_text("previous plot")
        self.assertEqual(run(self.path, "--plot", output, "--hour", 0, "--plot-top", -900).returncode, 2)
        self.assertEqual(output.read_text(), "previous plot")
        self.assertEqual(run(self.path, "--plot", output, "--hour", 0).returncode, 0)
        self.assertTrue(output.read_text().startswith("<svg"))
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), digest)
        self.assertFalse(list(output.parent.glob(".sounding-*")))

if __name__=="__main__":
    unittest.main(verbosity=2)
