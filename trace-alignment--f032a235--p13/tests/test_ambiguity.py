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
            fake["witness"] = item
            with self.assertRaisesRegex(Invalid, "same deviation"):
                verify_alternative(net, events, item, fake)

    def test_reorder_and_id_change_do_not_count(self):
        self.assertEqual(self.run_case("AA")[-1]["status"], "exhausted")
        self.assertEqual(self.run_case("AB", limit=1)[-1]["status"], "budget")
