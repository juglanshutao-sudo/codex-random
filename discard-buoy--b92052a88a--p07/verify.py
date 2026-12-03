"""Run acceptance, rule-counterexample and negative cases offline."""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
import buoy

ROOT = Path(__file__).resolve().parent
CFG = "examples/club.json"
CSV = "examples/club.csv"


def cli(*args):
    return subprocess.run([sys.executable, "buoy.py", *args], cwd=ROOT, capture_output=True, text=True)


def model(boats, quota=1):
    races = list(map(str, range(len(next(iter(boats.values()))))))
    cfg = dict(races=races, boats=list(boats), discards=quota)
    rows = {(boat,r):buoy.Score(Fraction(p), "", True, "")
            for boat, scores in boats.items() for r,p in zip(races,scores)}
    return buoy.audit(cfg,rows)


class Acceptance(unittest.TestCase):
    def test_demo_and_correction(self):
        for command, fixture in [
            (["rank",CFG,CSV],"club.txt"),
            (["compare",CFG,CSV,"examples/corrected.csv"],"correction.txt"),
            (["compare",CFG,CSV,"examples/corrected.csv","--json"],"correction.json"),
            (["rank","data/paris/series.json","data/paris/scores.csv"],"paris.txt")
        ]:
            p = cli(*command)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(p.stdout,(ROOT/"evidence"/fixture).read_text())
        data = json.loads(cli("compare",CFG,CSV,"examples/corrected.csv","--json").stdout)
        self.assertEqual([c["boat"] for c in data["standing_changes"]],["Beacon","Alder"])
        self.assertEqual(data["before"]["ties"][0]["excluded"],[True,True])
        self.assertEqual(data["corrected_cells"][0]["after"]["points"],"3/2")

    def test_tie_decision_change(self):
        args = ["compare","examples/tie.json","examples/tie-before.csv","examples/tie-after.csv"]
        report = json.loads(cli(*args,"--json").stdout)
        self.assertEqual(report["standing_changes"],[])
        [change] = report["tie_changes"]
        self.assertEqual((change["kind"],change["boats"]),("changed",["A","B"]))
        self.assertEqual((change["before"]["rule"],change["before"]["counted_position"]),("A8.1",1))
        self.assertEqual((change["after"]["rule"],change["after"]["race"]),("A8.2","r3"))
        self.assertEqual(change["after"]["excluded"],[True,True])
        self.assertEqual(cli(*args).stdout,(ROOT/"evidence/v2-review-replay.txt").read_text())
        for sheets, kind in [
            ([CSV,"examples/corrected.csv"],"removed"),
            (["examples/corrected.csv",CSV],"created")
        ]:
            changes=json.loads(cli("compare",CFG,*sheets,"--json").stdout)["tie_changes"]
            self.assertEqual([row["kind"] for row in changes],[kind])
        # Opposite winner still refers to the same unordered pair.
        a={"boats":["X","Y"],"winner":"X"}
        b={"boats":["Y","X"],"winner":"Y"}
        self.assertEqual(buoy.tie_changes([a],[b]),[dict(boats=["X","Y"],kind="changed",before=a,after=b)])
        self.assertEqual(buoy.tie_changes([a],[a]),[])

    def test_progression(self):
        args = ["history",CFG,CSV,"examples/club-schedule.json","--corrected","examples/corrected.csv"]
        report = json.loads(cli(*args,"--json").stdout)
        self.assertEqual(cli(*args).stdout,(ROOT/"evidence/club-history.txt").read_text())
        self.assertEqual([r["allowance"] for r in report["stages"]],[0,0,1])
        self.assertEqual(report["first_allowance"],"Sun-AM")
        self.assertEqual(report["first_corrected_rank_change"],"Sun-AM")
        self.assertEqual(report["first_corrected_tie_change"],"Sun-AM")
        for stage in report["stages"][:2]:
            self.assertEqual(stage["standings"],stage["corrected_standings"])
        self.assertEqual(report["stages"][-1]["corrected_standings"][0],
                         dict(boat="Beacon",rank=1,net="5/2",excluded=["Sat-AM"]))
        same = json.loads(cli(*args[:-1],CSV,"--json").stdout)
        self.assertIsNone(same["first_corrected_rank_change"])
        self.assertIsNone(same["first_corrected_tie_change"])

    def test_progression_extract(self):
        args=["history","data/paris/series.json","data/paris/scores.csv","data/paris/practice-schedule.json"]
        report=json.loads(cli(*args,"--json").stdout)
        self.assertEqual(cli(*args).stdout,(ROOT/"evidence/paris-history.txt").read_text())
        self.assertEqual(report["first_allowance"],"III")
        self.assertEqual([x["allowance"] for x in report["stages"]],[0,0]+[1]*7)
        self.assertEqual([r["net"] for r in report["stages"][-1]["standings"]],["30","51","71"])
        self.assertEqual([r["boat"] for r in report["stages"][2]["standings"]],["NED","NOR","DEN"])
        self.assertNotIn("first_corrected_rank_change",report)

    def test_schedule_errors_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"instructions.json"
            args=["history",CFG,CSV,str(path),"--json"]
            for allowances in ([1],[0,1,0],[0,False,1],[0,0],[],[0,0,4]):
                with self.subTest(allowances=allowances):
                    path.write_text(json.dumps(dict(authority="SI 2",allowances=allowances)))
                    output=cli(*args)
                    self.assertEqual(output.returncode,2)
                    self.assertFalse(output.stdout)
            path.write_text(json.dumps(dict(authority="SI 2",allowances=[0,1])))
            report=json.loads(cli(*args).stdout)
            self.assertEqual(report["first_allowance"],"Sat-PM")

    def test_real_extract(self):
        result = json.loads(cli("rank","data/paris/series.json","data/paris/scores.csv","--json").stdout)
        self.assertEqual([(r["boat"],r["net"],r["excluded"]) for r in result["standings"]],
                         [("NED","30",["IX"]),("DEN","51",["II"]),("NOR","71",["III"])])

    def test_discard_oracle(self):
        # Enumerate every eligible subset and minimize net, then earliest discarded indices.
        for points in product([1,2,3], repeat=3):
            for flags in product([False,True], repeat=3):
                for quota in range(3):
                    scores = {("A",i):buoy.Score(Fraction(p),"",f,"")
                              for i,(p,f) in enumerate(zip(points,flags))}
                    eligible=[i for i,f in enumerate(flags) if f]
                    choices=combinations(eligible,min(quota,len(eligible)))
                    net, drops=min((sum(p for i,p in enumerate(points) if i not in selection),selection)
                                   for selection in choices)
                    out=buoy.score_boat("A",range(3),scores,quota)
                    self.assertEqual((out.net,sorted(out.dropped)),(net,list(drops)))

    def test_multiway_and_shared(self):
        data=model({"A":[1,3,9],"B":[3,1,9],"C":[2,2,8],"D":[1,3,9]})
        self.assertEqual([(r["boat"],r["rank"]) for r in data["standings"]],
                         [("B",1),("A",2),("D",2),("C",4)])
        rules={tuple(d["boats"]):d for d in data["ties"]}
        self.assertEqual(rules["B","A"]["race"],"1")
        self.assertEqual(rules["A","D"]["rule"],"shared")
        self.assertEqual(rules["A","C"]["rule"],"A8.1")

    def test_exact_fraction(self):
        data=model({"A":["1/10","2/10"],"B":["0.2","0.1"]},quota=0)
        self.assertEqual([r["net"] for r in data["standings"]],["3/10","3/10"])
        self.assertEqual(data["ties"][0]["winner"],"B")

    def test_input_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"scores.csv"
            head,*rows=(ROOT/CSV).read_text().splitlines()
            path.write_text("\n".join([head,*reversed(rows)]))
            self.assertEqual(cli("rank",CFG,CSV,"--json").stdout,cli("rank",CFG,str(path),"--json").stdout)

    def test_rejections(self):
        original=(ROOT/CSV).read_text()
        config=json.loads((ROOT/CFG).read_text())
        cases=[
            (config,original.replace("DNE,no","DNE,yes"),"DNE"),
            (config,original.replace("7,DNE,no","7,,no").replace("Decision 3",""),"protected"),
            (config,original.replace(",1,,yes",",1/0,,yes"),"fraction"),
            (config,original.replace(",1,,yes",",0,,yes"),"positive"),
            (config,original+original.splitlines()[1]+"\n","duplicate"),
            (config,original.rsplit("\n",2)[0],"missing"),
            (config,original.replace("Alder","Aldr"),"unknown"),
            (dict(config,rules="Appendix B"),original,"unsupported"),
            (dict(config,discards=True),original,"discards"),
            (dict(config,races=["morning","morning"]),original,"unique")
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cfg, csv = Path(tmp)/"series.json",Path(tmp)/"scores.csv"
            for setup,sheet,error in cases:
                with self.subTest(error=error):
                    cfg.write_text(json.dumps(setup))
                    csv.write_text(sheet)
                    p=cli("rank",str(cfg),str(csv))
                    self.assertEqual(p.returncode,2)
                    self.assertFalse(p.stdout)
                    self.assertIn(error,p.stderr)


if __name__=="__main__":
    unittest.main(verbosity=2)
