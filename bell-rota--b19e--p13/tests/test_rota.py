import csv
import io
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run_cli(*args):
    return subprocess.run([sys.executable, str(ROOT / 'bell_rota.py'), *map(str, args)],
                          text=True, capture_output=True)


def fixture(events, change=200, hands=2):
    return {"title":"Etude", "hands":[{"ringer":"May", "side":s, "change_ms":change}
            for s in ("L","R")[:hands]], "notes":[
                {"at_ms":t, "hold_ms":d, "bell":b} for t,d,b in events]}


def oracle(score):
    """Enumerate every complete assignment. Check intervals and instrument chains offline."""
    notes = sorted(score["notes"], key=lambda n:n["at_ms"])
    hands = score["hands"]
    best = None
    for assignment in itertools.product(range(len(hands)),repeat=len(notes)):
        valid = True
        cost = 0
        for i, (n,h) in enumerate(zip(notes,assignment)):
            hand = hands[h]
            if n["bell"] not in hand.get("bells",[n["bell"]]) or n.get("hand",hand["ringer"]+"."+hand["side"]) != hand["ringer"]+"."+hand["side"]:
                valid = False
            before_h = [j for j in range(i) if assignment[j]==h]
            before_b = [j for j in range(i) if notes[j]["bell"]==n["bell"]]
            last_h = before_h[-1:] 
            last_b = before_b[-1:]
            pickup = last_h != last_b
            cost += pickup
            for j in set(last_h+last_b):
                if n["at_ms"]-notes[j]["at_ms"]-notes[j]["hold_ms"] < (hand["change_ms"] if pickup else 0):
                    valid = False
        if valid:
            best = cost if best is None else min(cost,best)
    return best


class RotaTests(unittest.TestCase):
    def solve(self,score,fmt="json",*args):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"score.json";p.write_text(json.dumps(score))
            run=run_cli("plan",p,"--format",fmt,*args)
            self.assertIn(run.returncode,(0,1),run.stderr)
            return json.loads(run.stdout) if fmt=="json" else run.stdout

    def test_boundary_and_reuse(self):
        for gap,status in [(199,"impossible"),(200,"feasible")]:
            s=fixture([(0,600,"A"),(0,600,"B"),(600+gap,100,"C"),(600+gap,100,"B")])
            r=self.solve(s)
            self.assertEqual(r["status"],status)
            if status=="feasible": self.assertEqual(r["changes"],1)
            else:
                self.assertEqual(r["certificate"]["at_ms"],799)
                self.assertEqual(r["certificate"]["frontier_states"],2)
                self.assertTrue(r["certificate"]["hall_groups"])

    def test_same_bell_overlap(self):
        r=self.solve(fixture([(0,20,"G5"),(19,5,"G5")],0))
        self.assertEqual(r["certificate"]["reason"],"one_physical_bell")

    def test_text_csv_and_signed_artifact(self):
        score=fixture([(0,15,"C5"),(15,15,"C5"),(100,20,"D5")],30,1)
        self.assertIn("May.L",self.solve(score,"chart"))
        self.assertEqual([r["action"] for r in csv.DictReader(io.StringIO(self.solve(score,"csv")))],["preload","keep","pickup"])
        with tempfile.TemporaryDirectory() as d:
            s=Path(d)/"s";s.write_text(json.dumps(score))
            p=Path(d)/"plan";p.write_text(run_cli("plan",s).stdout)
            self.assertEqual(run_cli("verify",s,p).returncode,0)
            doc=json.loads(p.read_text());doc["rows"][0]["hand"]="Lost.L";p.write_text(json.dumps(doc))
            self.assertEqual(run_cli("verify",s,p).returncode,2)

    def test_csv_gives_exact_handoff_preparation(self):
        out=run_cli("plan",ROOT/"examples/gallery.json","--format","csv")
        rows=list(csv.DictReader(io.StringIO(out.stdout)))
        handoff=rows[6]
        self.assertIn("pickup_start_ms",handoff)
        self.assertEqual([handoff[k] for k in ("bell","from_hand","hand","pickup_start_ms","change_ms","at_ms","earliest_ms")],
                         ["G5","Bo.L","Bo.R","1030","220","1250","1250"])
        for row in rows:
            if row["action"]=="pickup":
                self.assertEqual(int(row["pickup_start_ms"])+int(row["change_ms"]),int(row["at_ms"]))
            else:
                self.assertEqual((row["pickup_start_ms"],row["change_ms"]),("",""))

    def test_pinned_handoff(self):
        score=fixture([(0,100,"A"),(110,10,"A")],11)
        for n,h in zip(score['notes'],["May.L","May.R"]):n["hand"]=h
        self.assertEqual(self.solve(score)["status"],"impossible")
        score["hands"][1]["change_ms"]=10
        plan=self.solve(score)
        self.assertEqual(plan["rows"][-1]["action"],"pickup")
        self.assertEqual(plan["rows"][-1]["from_hand"],"May.L")

    def test_small_scores_match_global_oracle(self):
        from rota import parse, solve
        rng=random.Random(19503)
        cases=0
        for length in range(1,7):
            for _ in range(80):
                t=0;events=[]
                for i in range(length):
                    t+=rng.choice([0,1,2,3]);events.append((t,rng.choice([1,2]),rng.choice("ABC")))
                s=fixture(events,rng.choice([0,1,2]))
                if rng.random()<0.4:s["hands"][0]["bells"]=["A","C"]
                if rng.random()<0.25:rng.choice(s["notes"])["hand"]="May.R"
                expected=oracle(s);r=solve(parse(s))
                self.assertEqual((r["status"],r.get("changes")),("impossible",None) if expected is None else ("feasible",expected),s)
                cases+=1
        self.assertEqual(cases,480)

    def test_limits_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"score.json";s=fixture([(0,1,"A"),(2,1,"B")]);p.write_text(json.dumps(s))
            q=run_cli("plan",p,"--budget",1)
            self.assertEqual(q.returncode,3,q.stderr)
            self.assertEqual(json.loads(q.stdout)["status"],"undetermined")
            s["notes"][0]["hold_ms"]=True;p.write_text(json.dumps(s))
            self.assertEqual(run_cli("plan",p).returncode,2)


if __name__=="__main__":
    unittest.main()
