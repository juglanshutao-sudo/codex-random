import json
from pathlib import Path
import tempfile
import unittest
from fractions import Fraction as F

from aftershock import audit, exchange, frontier, load_design, scenario

ROOT = Path(__file__).resolve().parent


class BlockDesignTests(unittest.TestCase):
    def setUp(self):
        self.t, self.b = load_design(ROOT / "examples/bridge.json")

    def test_bridge_and_repair(self):
        first = audit(self.t, self.b, ("D", "A"))["cases"]
        self.assertEqual(first[0]["selected"], 2)
        self.assertEqual((first[-1]["estimable"], first[-1]["selected"]), (6, None))
        self.assertEqual(first[-1]["components"], [list("ABC"), list("DEF")])
        self.assertIsNone(first[-1]["worst_all_pairs"])
        changed = exchange(self.b, ["B2", "C", "B5", "E"])
        report = audit(self.t, changed, ("A", "D"))
        self.assertEqual(first[0]["pair_count"], 15)
        self.assertEqual([c["selected"] for c in report["cases"]], [F(6, 5)] + [F(3, 2)] * 6 + [3])
        self.assertTrue(all(c["estimable"] == 15 for c in report["cases"]))
        self.assertEqual(report["replications"], audit(self.t, self.b, ("A", "D"))["replications"])

    def test_exhaustive_neighborhood(self):
        result = frontier(self.t, self.b, ("A", "D"))
        self.assertEqual((result["legal_exchanges"], result["distinct_designs"], result["robust_designs"]), (54, 23, 18))
        self.assertTrue(result["original_reappears"])
        scores = [(r["intact_selected"], r["worst_after_loss"], r["design_count"]) for r in result["robust_groups"]]
        self.assertEqual(scores, [(F(10, 11), 9, 4), (F(8, 7), F(22, 3), 8), (F(6, 5), 6, 6)])
        self.assertTrue(all(r["pareto"] for r in result["robust_groups"]))

    def test_balanced_fano(self):
        t, b = load_design(ROOT / "examples/fano.json")
        case = scenario(t, b, None)
        self.assertEqual({r["variance_factor"] for r in case["pairs"]}, {F(6, 7)})
        self.assertEqual(len(case["pairs"]), 21)

    def test_variable_capacity_one_block_loss_and_isolation(self):
        t = ("A", "B", "C", "D")
        b = {"single": ("D",), "triple": ("A", "B", "C")}
        cases = audit(t, b, ("A", "C"))["cases"]
        self.assertEqual([c["estimable"] for c in cases], [3, 3, 0])
        self.assertEqual([c["selected"] for c in cases], [2, 2, None])
        self.assertEqual(cases[-1]["components"], [[x] for x in t])
        only = audit(t, {"one": ("A", "C")}, ("A", "C"))
        self.assertEqual(only["cases"][1]["estimable"], 0)

    def test_bad_swap(self):
        for args in [["B1","A","B1","B"], ["B1","A","B2","B"], ["B1","X","B2","C"]]:
            with self.assertRaises(ValueError):
                exchange(self.b, args)

    def test_malformed_input(self):
        texts = [json.dumps(d) for d in [
            None, {"treatments":["A","B"],"blocks":{"x":["C"]}},
            {"treatments":["A","B"],"blocks":{"x":["A","A"]}},
            {"treatments":["A","A"],"blocks":{"x":["A"]}},
            {"treatments":["A","B"],"blocks":{}},
        ]]
        texts.append('{"treatments":["A","B"],"blocks":{"x":["A"],"x":["B"]}}')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "design.json"
            for body in texts:
                path.write_text(body, encoding="utf-8")
                with self.subTest(body=body), self.assertRaises(ValueError):
                    load_design(path)


if __name__ == "__main__":
    unittest.main()
