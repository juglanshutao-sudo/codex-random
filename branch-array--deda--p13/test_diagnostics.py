import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from array_archive import Archive, Error

HERE = Path(__file__).resolve().parent


class DiagnosticsTests(unittest.TestCase):
    def test_diff_random_ranges_and_visits(self):
        rng = random.Random(140987)
        for n in (0,1,2,3,31,128,257):
            for _ in range(10):
                old = [rng.randrange(5) for _ in range(n)]
                new = [rng.randrange(5) if rng.random()<0.2 else v for v in old]
                a = Archive()
                a.apply(dict(op="init",id="A",values=old))
                a.apply(dict(op="edit",id="B",parent="A",changes=list(
                    [i,v] for i,v in enumerate(new) if v != old[i])))
                diff = a.diff("A","B")
                rows = []
                last_stop = -1
                for span in diff["ranges"]:
                    self.assertGreater(span["start"],last_stop)
                    last_stop = span["stop"]
                    self.assertEqual(span["before"],old[span["start"]:last_stop])
                    self.assertEqual(span["after"],new[span["start"]:last_stop])
                    rows.extend(range(span["start"],last_stop))
                self.assertEqual(rows,[i for i,x in enumerate(old) if x!=new[i]])
                self.assertLessEqual(diff["visits"],max(0,2*n-1))

    def test_explain_each_merged_cell(self):
        events=json.loads((HERE/"examples"/"roster.json").read_text())
        a=Archive()
        for ev in events:
            a.apply(ev)
        roles=["unchanged","resolved","resolved","left-only","unchanged","unchanged","both","right-only"]
        for i,outcome in enumerate(roles):
            report=a.explain("final",i)
            self.assertEqual(report["outcome"],outcome)
            self.assertEqual(report["sources"]["base"]["version"],"day")
        self.assertEqual(a.explain("desk",1)["outcome"],"changed")
        self.assertEqual(a.explain("desk",0)["outcome"],"inherited")
        self.assertEqual(a.explain("day",1)["outcome"],"initial")
        for i in [-1,8,True]:
            with self.assertRaises(Error):
                a.explain("final",i)

    def test_cli_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            def cli(op,*args):
                proc=subprocess.run([sys.executable,"-B",str(HERE/"branch_array.py"),op,
                                    str(Path(tmp)/"test.db"),*args],text=True,capture_output=True)
                self.assertEqual(proc.returncode,0,proc.stderr)
                return json.loads(proc.stdout)
            cli("import",str(HERE/"examples"/"roster.json"))
            diff=cli("diff","desk","final")
            self.assertEqual(diff["ranges"],[dict(start=2,stop=3,before=[5],after=[6]),
                                             dict(start=7,stop=8,before=[2],after=[8])])
            self.assertEqual(cli("explain","final","2")["value"],6)

class ReuseTests(unittest.TestCase):
    def test_rebuilt_arrays_share_roots_without_ambiguity(self):
        for canonical in (False,True):
            a=Archive(canonical=canonical)
            a.apply(dict(op="init",id="a",values=list(range(65))))
            for name in ["b","c"]:
                a.apply(dict(op="edit",id=name,parent="a",changes=[[i,-i-1] for i in range(65)]))
            self.assertEqual(a.roots["b"] is a.roots["c"],canonical)
            self.assertEqual(a.diff("b","c")["visits"],1 if canonical else 129)
            self.assertEqual(a.preview("a","b","c").visits,1 if canonical else 129)
            a.apply(dict(op="edit",id="d",parent="b",changes=[[0,15]]))
            self.assertIsNot(a.roots["c"],a.roots["d"])
            self.assertEqual(a.at("c",0),-1)

    def test_read_only_batch_and_next_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"r.db")
            def cli(*args,raw=None,code=0):
                proc=subprocess.run([sys.executable,"-B",str(HERE/"branch_array.py"),
                                     args[0],db,*args[1:]],input=raw,text=True,capture_output=True)
                self.assertEqual(proc.returncode,code,proc.stderr)
                return json.loads(proc.stdout if not code else proc.stderr)
            cli("import",str(HERE/"examples"/"roster.json"))
            requests=[["show","day"],["diff","desk","final"],["explain","final",2],
                      ["bases","desk","floor"],["preview","day","desk","floor"],["graph"],["export"]]
            response=cli("batch","-",raw=json.dumps(requests))
            self.assertEqual(response["replayed_events"],4)
            self.assertEqual(response["snapshot_last"],"final")
            self.assertEqual(response["results"],[cli(*map(str,q)) for q in requests])
            for invalid in [[["apply", "{}"]], [["show","day"], ["show","absent"]], [["explain","final",True]]]:
                response=cli("batch","-",raw=json.dumps(invalid),code=2)
                self.assertIn("query",response["error"])
            cli("apply",json.dumps(dict(op="edit",id="next",parent="final",changes=[])))
            response=cli("batch","-",raw='[["show","next"]]')
            self.assertEqual(response["replayed_events"],5)
            self.assertEqual(response["snapshot_last"],"next")
