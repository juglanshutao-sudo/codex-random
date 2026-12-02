import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from board import AIMS, HITS, Model, State, settle, status
from coach import Coach, chart_chance, readout, route
from practice import read_training
from darts import Leg, read

ROOT = Path(__file__).parent.resolve()


class Rules(unittest.TestCase):
    def test_all_bust_causes_undo_earlier_darts(self):
        for hit, reason in [("T20", "overscore"), ("S15", "leave one"), ("S16", "zero without double")]:
            s, _ = settle(State(32, 32, 3, 2), "S16")
            s, outcome = settle(s, hit)
            self.assertEqual(s, State(32, 32, 3, 1))
            self.assertIn(reason, outcome)

    def test_bull_miss_and_third_dart(self):
        s, result = settle(State(50, 50, 3, 1), "DB")
        self.assertEqual((status(s), result), ("WON", "CHECKOUT"))
        s, _ = settle(State(50, 50, 3, 1), "SB")
        self.assertEqual(s, State(50, 25, 2, 1))
        s, _ = settle(s, "M")
        self.assertEqual(s, State(50, 25, 1, 1))
        s, _ = settle(s, "S5")
        self.assertEqual((s, status(s)), (State(20,20,3,0), "LOST"))

    def test_each_scorable_total_and_all_horizons(self):
        totals = {0, 25, 50} | {i*n for i in (1,2,3) for n in range(1,21)}
        doubles = {2*n for n in range(1,21)} | {50}
        reachable = doubles
        c = Coach(Model({"base":"perfect"}))
        for darts in (1, 2, 3):
            if darts > 1:
                reachable = {x+y for x in reachable for y in totals}
            for s in range(2,171):
                self.assertEqual(c.best(s,s,darts,1), float(s in reachable))
                r = route(s,darts)
                self.assertEqual(bool(r), s in reachable)
                if r:
                    self.assertEqual(sum(HITS[a][0] for a in r), s)
                    self.assertTrue(HITS[r[-1]][1])

    def test_exact_stochastic_hand_tree_and_170(self):
        rows={a:{"M":1} for a in AIMS}
        rows.update(D1={"D1":1,"S1":1}, D2={"D1":2,"M":3})
        c=Coach(Model({"overrides":rows}))
        self.assertAlmostEqual(c.best(2,2,2,1), .7)
        self.assertAlmostEqual(c.best(2,2,3,1), .82)
        self.assertEqual(c.rank(State(2,2,2,1))[0][0], "D2")
        self.assertAlmostEqual(Coach(Model({})).best(170,170,3,1), .36**2*.18)

    def test_csv_and_matched_policy_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"throws.csv"
            path.write_text("aim,hit\nD1,D1\nD1,S1\nD2,D1\nD2,D1\nD2,M\nD2,M\nD2,M\n")
            model=read_training(path,"bench")
            self.assertEqual(model.config["overrides"]["D2"], {"D1":2,"M":3})
            self.assertEqual(readout(model,"D1",State(2,2,2,1)), (.5,.5))
            self.assertAlmostEqual(chart_chance(model,State(2,2,2,1)), .5)
            self.assertGreaterEqual(Coach(model).best(2,2,2,1), .7)
            path.write_text("aim,hit\nD2,ZZ\n")
            with self.assertRaisesRegex(ValueError,"row 2"):
                read_training(path,"bad")

    def test_equal_deadline_chances_prefer_checkout_now(self):
        c=Coach(Model({"base":"perfect"}))
        self.assertEqual(c.rank(State(32,32,3,2))[0], ("D16",1.0))
        self.assertEqual(c.rank(State(50,50,3,2))[0], ("DB",1.0))
        self.assertNotIn(c.rank(State(45,45,3,2))[0][0], ("T20","T19","T18"))

    def test_events_and_profile_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"round.json"
            leg=Leg(45,2,27,Model({})); leg.throw("S5"); leg.save(p)
            other=Leg.load(p)
            self.assertEqual(other.throw("D20"), leg.throw("D20"))
            data=read(p); data["events"][0]["after"]+=1; p.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,"mismatch"):
                Leg.load(p)
        for bad in [{"Q1":3},{"D16":0},{"S16":True},{"D16":-1},{}]:
            with self.assertRaises(ValueError):
                Model({"overrides":{"D16":bad}})

    def test_public_cli_complete_game_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a leg.json"
            def cli(args, lines=""):
                r=subprocess.run([sys.executable,"-B",str(ROOT/"darts.py"),*args],
                                 input=lines,capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr)
                return r.stdout
            start=cli(["play","--score","32","--profile","perfect","--seed","0","--save",str(p)],"s16\nt20\nquit\n")
            self.assertIn("BUST: overscore   | 32 left",start)
            end=cli(["resume",str(p)],"d16\n")
            self.assertIn("CHECKOUT WON",end)
            self.assertIn("CHECKOUT WON",cli(["replay",str(p)]))
            self.assertIn("DRILL ENDED",cli(["play","--score","2","--visits","1","--profile","perfect"],"s1\n"))


if __name__=="__main__":
    unittest.main(verbosity=2)
