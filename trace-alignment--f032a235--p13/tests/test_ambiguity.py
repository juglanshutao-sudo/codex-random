import copy
from pathlib import Path
import unittest

from ambiguity import find, verify_alternative
from model import Invalid, Net, read_json
from search import align

ROOT = Path(__file__).resolve().parents[1]


class Alternatives(unittest.TestCase):
    def run_case(self, labels, limit=100):
        raw = read_json(ROOT / "examples/tie.json")
        for tr, label in zip(raw["transitions"], labels):
            tr["label"] = label
        events, net = [(9, "C")], Net(raw)
        primary = align(net, "m", events, 100)
        return net, events, primary, find(net, events, primary, limit)

    def test_material_tie_both_id_orders(self):
        for labels in ["AB", "BA"]:
            net, events, item, result = self.run_case(labels)
            self.assertEqual(result["status"], "alternative")
            verify_alternative(net, events, item, result)
            fake = copy.deepcopy(result)
            fake["witness"] = {k:item[k] for k in ("cost", "deviations", "steps")}
            with self.assertRaisesRegex(Invalid, "same deviation"):
                verify_alternative(net, events, item, fake)

    def test_reorder_and_id_change_do_not_count(self):
        self.assertEqual(self.run_case("AA")[-1]["status"], "exhausted")
        self.assertEqual(self.run_case("AB", limit=1)[-1]["status"], "budget")

    def test_negative_certificate_tampering(self):
        net, events, item, result = self.run_case("AA")
        self.assertEqual(verify_alternative(net, events, item, result), "exhausted")
        result["potential"].pop()
        result["states_seen"] -= 1
        with self.assertRaisesRegex(Invalid, "open proof"):
            verify_alternative(net, events, item, result)

    def test_zero_cost_cycle_after_goal(self):
        raw = read_json(ROOT / "examples/tie.json")
        raw["initial"] = raw["final"]
        raw["costs"]["model"] = 0
        raw["transitions"] = [dict(id="loop", label="A", pre={"t":1}, post={"t":1})]
        net = Net(raw)
        item = align(net, "m", [], 100)
        alt = find(net, [], item, 100)
        self.assertEqual(verify_alternative(net, [], item, alt), "alternative")
        self.assertEqual(alt["witness"]["cost"], 0)
