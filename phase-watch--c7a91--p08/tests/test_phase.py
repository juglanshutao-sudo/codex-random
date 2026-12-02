import csv
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from extended import delimiter, excel_time, read_report
from phase_math import fold, largest_arcs, next_window

BND = ROOT/"examples/boundaries.txt"


def cli(file, out, target="DEMO", basis="HJD", epoch="2450000", period="1", *extra):
    return subprocess.run([sys.executable,str(ROOT/"phase_watch.py"),str(file),"--out",str(out),
                           "--target",target,"--basis",basis,"--epoch",epoch,"--period",period,*extra],
                          capture_output=True,text=True)


class PhaseTests(unittest.TestCase):
    def test_pre_epoch_and_exact_boundary(self):
        self.assertEqual(fold(F("2449999.25"),F("2450000"),F(1)),(-1,F(".25")))
        self.assertEqual(fold(F(".3"),F(0),F(".1")),(3,0))

    def test_ties_and_duplicate(self):
        arcs=largest_arcs([F(0),F(".5"),F(".5")])
        self.assertEqual([(a.start,a.width,a.wraps) for a in arcs],[(0,F(".5"),False),(F(".5"),F(".5"),True)])
        self.assertEqual(largest_arcs([F(".2"),F(".2")])[0].width,1)
        self.assertEqual(largest_arcs([]),[])

    def test_window_active_boundary(self):
        arc=largest_arcs([F(".25"),F(".4")])[0]
        self.assertEqual(next_window(arc,0,1,F(".1")),(F("-.6"),F(".1"),F(".25")))
        self.assertEqual(next_window(arc,0,1,F(".25")),(F(".4"),F(".4"),F("1.25")))

    def test_date_and_separator(self):
        self.assertEqual(delimiter("TAB"),"\t")
        self.assertEqual(delimiter("59"),";")
        self.assertEqual(excel_time("01/01/2000 12:00 p.m."),2451545)
        self.assertEqual(excel_time("01/01/2000 12:00 AM"),F("2451544.5"))
        with self.assertRaises(ValueError): excel_time("01/32/2000 01:00 PM")
        with self.assertRaises(ValueError): delimiter("|")

    def test_mid_file_parameters(self):
        data = BND.read_text().splitlines()
        sample="\n".join(data[:7]+[data[7].replace("2449999.25","2450000.25")]).replace("#DATE=HJD","#DATE=JD")
        sample+="\n#DATE=EXCEL\n#OBSCODE=SECOND\n"+data[7].replace("2449999.25","01/01/2000 12:00:00 PM")
        rows,_=read_report(sample.encode(),"DEMO",[],"JD")
        self.assertEqual([r.observer for r in rows],["DEMO","SECOND"])
        self.assertEqual(rows[1].time,2451545)
        with self.assertRaisesRegex(ValueError,"incompatible"):
            read_report(sample.replace("EXCEL","HJD").encode(),"DEMO",[],"JD")

    def test_end_to_end_graph_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"
            proc=cli(BND,out,"DEMO","HJD","2450000","1","--bands","B,V,R,I","--after","2450002.1")
            self.assertEqual(proc.returncode,0,proc.stderr)
            rep=json.loads((out/"coverage.json").read_text())
            with (out/"observations.tsv").open() as handle:
                rows=list(csv.DictReader(handle,delimiter="\t"))
            self.assertEqual(len(rows),7)
            self.assertEqual(rows[0]["phase_exact"],"1/4")
            band=rep["filters"]["V"]
            self.assertEqual((band["distinct_phases"],band["detections"],band["fainter_than"]),(2,3,1))
            win=band["widest_arcs"][0]
            self.assertEqual(win["start_lines"],[9,10])
            self.assertEqual(win["width_exact"],"17/20")
            self.assertEqual(win["next_window"],{"start":"2450001.4","available_from":"2450002.1","end":"2450002.25"})
            self.assertEqual(rep["filters"]["R"]["status"],"no_detections")
            self.assertEqual(rep["filters"]["I"]["fainter_than"],0)
            self.assertEqual(rep["filters"]["B"]["widest_arcs"][0]["width_exact"],"1")
            root=ET.parse(out/"phase.svg")
            marks=[g for g in root.iter() if "data-line" in g.attrib]
            self.assertEqual(len(marks),14)
            circles=[float(next(c for c in g if c.tag.endswith("circle")).get("cy"))
                     for g in marks if g.get("data-line") in {"8","9"} and g.get("data-cycle-copy")=="0"]
            self.assertLess(circles[0],circles[1])
            self.assertNotEqual(cli(BND,out).returncode,0)

    def test_error_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"
            for basis,period in [("JD","1"),("HJD","0"),("HJD","NaN")]:
                self.assertEqual(cli(BND,out,"DEMO",basis,"2450000",period).returncode,2)
                self.assertFalse(out.exists())
            for old,new,reason in [("11.0;0.01","bad;0.01","magnitude"),("11.0;0.01","11.0;-0.01","negative"),
                                   ("NO;STD","NO;DIF","MTYPE"),("0.01;V;NO","0.01;V","15 Extended")]:
                f=Path(tmp)/"bad.txt"
                f.write_text(BND.read_text().replace(old,new,1))
                p=cli(f,out)
                self.assertEqual(p.returncode,2)
                self.assertIn("line 8",p.stderr)
                self.assertIn(reason,p.stderr)
                self.assertFalse(out.exists())

    def test_public_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"full"
            p=cli(ROOT/"examples/sesar-1013184.txt",out,"S82 1013184","JD","2453640.791375469104","0.614318300907")
            self.assertEqual(p.returncode,0,p.stderr)
            rep=json.loads((out/"coverage.json").read_text())
            self.assertEqual(rep["selected_measurements"],291)
            self.assertEqual(len(rep["filters"]),5)
            self.assertEqual(sum(b["detections"] for b in rep["filters"].values()),291)
            self.assertTrue(all(0<F(b["widest_arcs"][0]["width_exact"])<1 for b in rep["filters"].values()))


if __name__=="__main__":
    unittest.main()
