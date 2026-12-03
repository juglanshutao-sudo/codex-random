from itertools import product
from pathlib import Path
import json
import random
import unittest

from model import Model, ModelError, serial
from warp import Engine


def load(name):
    return json.loads((Path(__file__).parent / "examples" / (name + ".json")).read_text())


class WarpTest(unittest.TestCase):
    def play(self, model="settlement", plan=None, seed=None):
        result = Engine(Model(load(model))).finish(load(plan) if plan else [], seed)
        self.assertTrue(result["match"])
        return result

    def test_known_cascade(self):
        r = self.play(plan="cascade")
        rows = r["optimistic"]["events"]
        self.assertEqual([(x["t"], x["id"], x["before"], x["after"]) for x in rows],
                         [(2, "opening", 0, 8), (3, "correction", 8, 15), (5, "quote", 15, 17),
                          (6, "quote/0", 0, 17), (7, "quote/0/0", 0, 17)])
        self.assertEqual(r["optimistic"]["state"], {"desk": 17, "clearing": 17, "ledger": 17})
        self.assertEqual([x["t"] for x in r["trace"] if x["action"] == "undo"], [5, 6, 7])
        first = next(x for x in r["trace"] if x["action"] == "gvt")
        self.assertEqual((first["bound"], first["committed"], first["history_left"]), (3, ["opening"], 3))
        self.assertEqual(first["frontier"], {"wire": 3, "ready": None, "anti_wait": None})

    def test_negative_first_does_not_cancel_new_version(self):
        r = self.play(plan="anti-first")
        wait, = [x for x in r["trace"] if x["action"] == "hold-"]
        kill, = [x for x in r["trace"] if x["action"] == "annihilate"]
        self.assertEqual((wait["token"], kill["token"], kill["location"]), (4, 4, "anti-first"))

    def test_annihilate_ready_and_replay_other_inputs(self):
        r = Engine(Model(load("settlement"))).finish(load("anti-first")[:7] + [
            ["deliver", "+quote/0#4"], ["deliver", "-quote/0"]])
        self.assertTrue(r["match"])
        self.assertIn("ready", [x.get("location") for x in r["trace"]])
        spec = load("settlement")
        spec["roots"].append({"id": "bonus", "to": "clearing", "kind": "adjust", "t": 7, "value": 3})
        plan = load("cascade")
        plan[6:6] = [["deliver", "+bonus"], ["run", "clearing"]]
        r = Engine(Model(spec)).finish(plan)
        self.assertTrue(r["match"])
        self.assertEqual(r["optimistic"]["state"]["clearing"], 20)
        self.assertIn(("bonus", False), [(x["id"], x["canceled"]) for x in r["trace"] if x["action"] == "undo"])

    def test_gvt_tie_boundary_and_tie_order(self):
        spec = {"horizon": 5, "initial": {"L": 0}, "rules": {"set": {"op": "set"}},
                "roots": [{"id": i, "to": "L", "kind": "set", "t": 5, "value": v}
                          for i, v in [("b", 9), ("a", 2)]]}
        e = Engine(Model(spec))
        r = e.finish([["deliver", "+b"], ["run", "L"], ["gvt"], ["deliver", "+a"], ["gvt"]])
        cuts = [x for x in r["trace"] if x["action"] == "gvt"]
        self.assertEqual([x["committed"] for x in cuts[:2]], [[], []])
        self.assertEqual(cuts[1]["frontier"]["ready"], 5)
        self.assertTrue(r["match"])
        self.assertEqual([x["after"] for x in r["optimistic"]["events"]], [2, 9])

    def test_late_input_suppresses_output(self):
        r = self.play("suppress", "suppress-order")
        self.assertEqual(r["optimistic"]["state"], {"stock": 4, "dock": 0})
        self.assertEqual([x["id"] for x in r["optimistic"]["events"]], ["debit", "offer"])

    def test_bounded_self_loop_and_empty(self):
        spec = {"horizon": 3, "initial": {"L": 0},
                "rules": {"pulse": {"op": "add", "send": {"to": "L", "kind": "pulse", "delay": 1, "value": "input"}}},
                "roots": [{"id": "p", "t": 0, "to": "L", "kind": "pulse", "value": 2}]}
        self.assertEqual(serial(Model(spec))["state"], {"L": 8})
        self.assertTrue(Engine(Model(spec)).finish([], 42)["match"])
        spec["roots"] = []
        r = Engine(Model(spec)).finish([])
        self.assertTrue(r["match"])
        self.assertEqual(r["optimistic"]["events"], [])

    def test_input_errors(self):
        spec = load("settlement")
        spec["roots"][0]["t"] = True
        with self.assertRaises(ModelError):
            Model(spec)
        spec = load("settlement")
        spec["rules"]["quote"]["send"]["delay"] = 0
        with self.assertRaises(ModelError):
            Model(spec)
        for command in [[["deliver", "-absent"]], [["run", "desk"]], [["unknown"]]]:
            with self.assertRaises(ModelError):
                Engine(Model(load("settlement"))).finish(command)
        with self.assertRaises(ModelError):
            Engine(Model(load("settlement"))).finish([], limit=1)

    def test_direct_cancellation_by_queue_position(self):
        from evidence.compare_cancel import compare
        rows = compare()
        compact = [(r["position"], r["deliveries"], r["anti_sent"], r["direct"])
                   for r in rows if r["policy"] == "direct"]
        self.assertEqual(compact, [
            ("wire", 5, 0, ["wire"]), ("ready", 6, 0, ["ready"]),
            ("processed/child-in-flight", 7, 1, ["wire"]), ("processed/both", 9, 2, []),
        ])
        for r in rows:
            self.assertEqual((r["commits"], r["state"]), (5, {"desk": 17, "clearing": 17, "ledger": 17}))

    def test_direct_random_orders(self):
        for sample in ("settlement", "suppress"):
            for seed in range(128):
                with self.subTest(model=sample, seed=seed):
                    e = Engine(Model(load(sample)), "direct")
                    r = e.finish([], seed)
                    self.assertTrue(r["match"])
                    self.assertEqual(e.wire, {})
                    self.assertTrue(all(not lp.history and not lp.ready and not lp.negatives
                                        for lp in e.lps.values()))

    def test_differential_1024_schedules(self):
        for model_seed, order_seed in product(range(16), range(64)):
            rnd = random.Random(model_seed)
            spec = {
                "horizon": 8, "initial": {"A": 1, "B": 0, "C": -1},
                "rules": {n: {"op": rnd.choice(["add", "set"]),
                              "send": {"to": rnd.choice("ABC"), "kind": rnd.choice("xy"),
                                       "delay": rnd.randint(1, 3), "value": rnd.choice(["input", "state"]),
                                       "at_least": rnd.randint(-4, 2)}} for n in "xy"},
                "roots": [{"id": f"r{i}", "t": rnd.randint(0, 6), "to": rnd.choice("ABC"),
                           "kind": rnd.choice("xy"), "value": rnd.randint(-3, 4)} for i in range(7)]}
            with self.subTest(model=model_seed, order=order_seed):
                model = Model(spec)
                result = Engine(model).finish([], order_seed)
                self.assertTrue(result["match"])
                rows = [x for x in result["trace"] if x["action"] == "gvt"]
                self.assertEqual(rows[-1]["history_left"], 0)


if __name__ == "__main__":
    unittest.main()
