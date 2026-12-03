import copy
import unittest
from terms import Invalid, Program
from trail import load, replay, solve
from test_trail import HERE, fixture


class GuidedRecursion(unittest.TestCase):
    def setUp(self):
        self.p = Program(fixture("recursive"))
        self.guide = load(HERE / "examples/stop.json")

    def test_stop_then_replay(self):
        result = solve(self.p, self.guide)
        self.assertEqual(replay(self.p, result)["dictionary"], "wrap(end)")
        forged = copy.deepcopy(result)
        del forged["choices"]["root.0"]
        with self.assertRaises(Invalid):
            replay(self.p, forged)

    def test_intervening_deterministic_goal(self):
        p = Program({"goal":"Hop(Int)","instances":[
            {"id":"bridge","head":"Hop(?t)","requires":["Keep(?t)"]},
            {"id":"again","head":"Keep(?t)","requires":["Hop(?t)"]},
            {"id":"done","head":"Keep(Int)","requires":[]}]})
        guide = {"root.0":"again","root.0.0.0":"done"}
        self.assertEqual(replay(p,solve(p,guide))["dictionary"], "bridge(again(bridge(done)))")

    def test_budget_even_when_every_goal_identical(self):
        guide = {**self.guide, "root.0":"wrap", "root.0.0":"end"}
        for depth, nodes, code in [(1,20,"depth_limit"), (10,2,"node_limit")]:
            result = solve(self.p, guide, depth, nodes)
            self.assertEqual(result["deferred_choices"], {"root.0.0":code})
        cert = solve(self.p,guide)
        cert["limits"]["depth"] = 1
        with self.assertRaises(Invalid):
            replay(self.p,cert)

    def test_no_further_guide_cycles_and_typos_fail(self):
        child = solve(self.p,{"root":"wrap"})["tree"]["children"][0]
        self.assertEqual((child["status"], child["ancestor"]), ("cycle","root"))
        for bad in [{"root":"wrap","root.0":"noSuchHead"}, {"root":"wrap","root.1":"end"}]:
            with self.assertRaises(Invalid):
                solve(self.p,bad)
