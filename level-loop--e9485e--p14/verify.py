"""Offline tests of the command-line entry point, published benchmark and rounding."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from level import reduce_route, controls, stations

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def cli(self, control, book, code=0, fmt="json"):
        result = subprocess.run([sys.executable, "-B", str(ROOT/"level.py"), str(control),
                                 str(book), "--format", fmt], cwd=self.folder,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if code == 2:
            self.assertEqual(result.stdout, "")
            return result.stderr
        return json.loads(result.stdout) if fmt == "json" else result.stdout

    def example(self, name, control=None, code=0, fmt="json"):
        return self.cli(SAMPLES/((control or name)+".json"), SAMPLES/(name+".csv"), code, fmt)

    def write(self, name, data):
        f = self.folder/name
        f.write_text(data, encoding="utf-8")
        return f

    def test_loop_adjustment_and_source_identity(self):
        a = self.example("courtyard")
        s, rows = a["summary"], a["stations"]
        self.assertEqual((s["observed_end_height_mm"], s["misclosure_mm"], s["adjusted_end_height_mm"]),
                         (100005, 5, 100000))
        self.assertEqual([r["correction_mm"] for r in rows], [-1,-2,-1,-1])
        self.assertEqual([r["line"] for r in rows], [2,3,4,5])
        self.assertEqual(a["sources"]["book"]["sha256"], hashlib.sha256((SAMPLES/"courtyard.csv").read_bytes()).hexdigest())

    def test_link_and_over_limit(self):
        a = self.example("canal")
        self.assertEqual((a["summary"]["misclosure_mm"], a["summary"]["adjusted_end_height_mm"]),(-2,25200))
        b = self.example("canal-over","canal",1)
        self.assertEqual((b["status"],b["summary"]["misclosure_mm"]),("over_limit",-32))
        self.assertIsNone(b["summary"]["adjusted_end_height_mm"])
        self.assertTrue(all("correction_mm" not in r and "adjusted_height_mm" not in r for r in b["stations"]))
        self.assertEqual(b["stations"][1]["foresight_mm"],1098)

    def test_published_icsm_table6(self):
        a = self.example("icsm-table6")
        self.assertEqual(a["summary"]["misclosure_mm"], -7)
        self.assertEqual([r["raw_height_mm"] for r in a["stations"]], [17865,16619,21743])
        self.assertEqual([r["adjusted_height_mm"] for r in a["stations"]], [17868,16623,21750])

    def test_archived_cli_output(self):
        for example,control,code in [("courtyard","courtyard",0),("canal","canal",0),("canal-over","canal",1),
                                     ("icsm-table6","icsm-table6",0)]:
            with self.subTest(example=example):
                text = self.example(example,control,code,"text")
                self.assertEqual(text, (ROOT/"evidence"/(example+".txt")).read_text(encoding="utf-8"))

    def test_no_adjustment_at_rounded_appearance_of_equality(self):
        control = json.loads((SAMPLES/"canal.json").read_text())
        control["rule"]["mm_per_sqrt_km"] = "1"
        con = self.write("rule.json",json.dumps(control))
        header = (SAMPLES/"canal.csv").read_text().splitlines()[0]
        for distance, code in [("999.999",1),("1000.000",0),("1000.001",0)]:
            with self.subTest(distance=distance):
                book = self.write("route.csv", header+"\nS,闸北基点,桥南基点,1.201,1.000,"+distance+"\n")
                a = self.cli(con,book,code)
                self.assertEqual(a["summary"]["limit_mm_display"],"1.000")
                self.assertEqual(a["summary"]["misclosure_mm"],1)

    def test_malformed_chain_and_numeric_input(self):
        src = (SAMPLES/"courtyard.csv").read_text()
        variants = [(src.replace("S02,TP-1","S02,OTHER"),"第 3 行"),
                    (src.replace("S03,","S02,"),"编号重复"),
                    (src.replace("TP-3,1.765","TP-1,1.765"),"重复经过点"),
                    (src.replace("BM-A,0.905","BM-Z,0.905"),"终点"),
                    (src.replace("1.135","NaN"),"三位小数"),
                    (src.replace("1.135","1.0004"),"三位小数"),
                    (src.replace(",70\n",",0\n"),"距离"),
                    (src.replace("S03,TP-2,TP-3", "S03,TP-2,BM-A"), "终点之后"),
                    (src.replace("foresight_m", "distance_m"),"表头"),
                    (src.replace(",1.135", ",extra,1.135"),"列数"),
                    (src.splitlines()[0]+"\n","缺少测站")]
        for data,expected in variants:
            with self.subTest(expected=expected):
                msg=self.cli(SAMPLES/"courtyard.json",self.write("bad.csv",data),2)
                self.assertIn(expected,msg)

    def test_malformed_control(self):
        source = (SAMPLES/"courtyard.json").read_text()
        for data,expected in [(source.replace('"type": "loop"','"type": "link"'),"首末点"),
                              (source.replace("100.000","99.000",1),"基准高程"),
                              (source.replace('"12"','"0"'),"大于零"),
                              (source.replace('"route":','"route":"X","route":'),"重复")]:
            self.assertIn(expected,self.cli(self.write("rule.json",data),SAMPLES/"courtyard.csv",2))

    def test_compensating_blunders_escape_closure(self):
        # Opposing mistakes in successive setups leave the measured endpoint unchanged.
        src = (SAMPLES/"courtyard.csv").read_text()
        bad = self.write("compensating.csv",src.replace("1.100","1.130").replace("1.350","1.320"))
        a, b = self.example("courtyard"), self.cli(SAMPLES/"courtyard.json",bad)
        self.assertEqual(a["summary"]["misclosure_mm"], b["summary"]["misclosure_mm"])
        self.assertEqual(a["stations"][0]["adjusted_height_mm"]-b["stations"][0]["adjusted_height_mm"],30)

    def test_repeat_reduction_preserves_prior_report_and_raw_book(self):
        control = controls((SAMPLES/"courtyard.json").read_bytes())
        rows = stations((SAMPLES/"courtyard.csv").read_bytes(), control)
        initial_rows = json.dumps(rows)
        first = reduce_route(control, rows)
        snapshot = json.dumps(first)
        control["rule"]["mm_per_sqrt_km"] = "1"
        for source in (rows, first["stations"]):
            second = reduce_route(control, source)
            self.assertEqual(second["status"], "over_limit")
            self.assertIsNone(second["summary"]["adjusted_end_height_mm"])
            self.assertTrue(all("correction_mm" not in r and "adjusted_height_mm" not in r
                                for r in second["stations"]))
        self.assertEqual(json.dumps(first),snapshot)
        self.assertEqual(json.dumps(rows),initial_rows)

    def test_intermediate_controls_fix_elevations_and_locate_discrepancies(self):
        c = "courtyard-control"
        good = self.example("courtyard",c)
        self.assertEqual([r["misclosure_mm"] for r in good["segments"]],[1,4])
        self.assertEqual(good["stations"][1]["adjusted_height_mm"],100164)
        self.assertEqual(good["stations"][-1]["adjusted_height_mm"],100000)
        self.assertEqual([r["correction_mm"] for r in good["stations"]],[-1,0,-3,-1])
        unchecked = self.example("courtyard-compensating","courtyard")
        bad = self.example("courtyard-compensating",c,1)
        self.assertEqual(unchecked["summary"]["misclosure_mm"],bad["summary"]["misclosure_mm"])
        self.assertTrue(bad["summary"]["whole_route_within_limit"])
        self.assertEqual([(r["first_line"], r["last_line"], r["misclosure_mm"]) for r in bad["segments"]],
                         [(2,3,-29),(4,5,34)])
        self.assertTrue(all("adjusted_height_mm" not in r for r in bad["stations"]))
        for case,book,code in [("pass","courtyard",0),("over","courtyard-compensating",1)]:
            self.assertEqual(self.example(book,c,code,"text"),
                             (ROOT/"evidence"/f"checkpoint-{case}.txt").read_text())

    def test_route_over_limit_even_when_each_piece_passes(self):
        control = (SAMPLES/"courtyard-control.json").read_text().replace("100.164","100.161")
        raw = (SAMPLES/"courtyard.csv").read_text().replace("1.800","1.797")
        a = self.cli(self.write("rule.json",control),self.write("measure.csv",raw),1)
        self.assertFalse(a["summary"]["whole_route_within_limit"])
        self.assertEqual([r["misclosure_mm"] for r in a["segments"]],[4,4])
        self.assertTrue(all(r["within_limit"] for r in a["segments"]))
        self.assertTrue(all("correction_mm" not in r for r in a["stations"]))

    def test_multiple_intermediate_marks_and_bad_order(self):
        c = json.loads((SAMPLES/"courtyard-control.json").read_text())
        mark = c["checks"][0]
        first = dict(mark,point="TP-1",height_m="100.379")
        for marks,code in [([first,mark],0),([mark,first],2),([mark,mark],2),
                           ([dict(mark,point="BM-A")],2),([dict(mark,point="missing")],2)]:
            c["checks"] = marks
            a = self.cli(self.write("c.json",json.dumps(c)),SAMPLES/"courtyard.csv",code)
            if code == 0:
                self.assertEqual(len(a["segments"]),3)
                self.assertEqual([r["adjusted_height_mm"] for r in a["stations"][:2]],[100379,100164])
            else:
                self.assertIn("中间基点",a)

    def test_rounding_over_400_uneven_routes(self):
        rng = random.Random(14537)
        for _ in range(400):
            c = controls((SAMPLES/"courtyard.json").read_bytes())
            n = rng.randint(2,20)
            ds = [rng.randrange(10000,300000) for _ in range(n)]
            m = rng.randrange(-9,10)
            # Set a generous explicit rule for this arithmetic test.
            c["rule"]["mm_per_sqrt_km"] = "150"
            rows = [{"distance_mm":d,"backsight_mm":1000+(m if i==0 else 0),
                     "foresight_mm":1000,"raw_delta_mm":m if i==0 else 0}
                    for i,d in enumerate(ds)]
            a = reduce_route(c,rows)
            self.assertEqual(a["summary"]["adjusted_end_height_mm"],100000)
            rows = a["stations"]
            self.assertEqual(sum(r["correction_mm"] for r in rows),-m)
            self.assertEqual(sum(r["adjusted_delta_mm"] for r in rows),0)
            for r in rows:
                exact = Fraction(-m*r["chainage_mm"],sum(ds))
                self.assertLessEqual(abs(exact-r["cumulative_correction_mm"]),Fraction(1,2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
