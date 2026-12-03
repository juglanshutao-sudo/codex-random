import json
import unittest
from pathlib import Path

from linear import evaluate

ROOT = Path(__file__).resolve().parent


def sample(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text())


def term(coefficient, *word):
    return {"coefficient": coefficient, "word": list(word)}


class LinearTests(unittest.TestCase):
    def test_annihilator_and_distinct_loop_explanations(self):
        out = evaluate(sample("annihilator"))
        self.assertEqual(out["result"], [])
        group, = out["steps"][-1]["groups"]
        self.assertEqual(group["coefficient"], {})
        self.assertEqual([(s["loops"], s["coefficient"]) for s in group["summands"]],
                         [(1, {"1": -1}), (0, {"1": 1})])

    def test_specialization_trap(self):
        rows = evaluate(sample("square-of-difference"))["result"]
        self.assertEqual([r["coefficient"] for r in rows], [{"0": -2, "1": 1}, {"0": 1}])

    def test_convolution_and_multiple_loops(self):
        data = {"n": 4, "factors": [[term({"0": 1, "2": -2}, "e1", "e3")],
                                     [term({"0": -1, "2": 3}, "e3", "e1")]]}
        out = evaluate(data)
        self.assertEqual(out["result"][0]["coefficient"], {"2": -1, "4": 5, "6": -6})
        self.assertEqual(out["steps"][-1]["groups"][0]["summands"][0]["loops"], 2)

    def test_empty_product_and_zero_factor(self):
        self.assertEqual(evaluate({"n": 1, "factors": []})["result"][0]["coefficient"], {"0": 1})
        self.assertEqual(evaluate({"n": 1, "factors": [[]]})["result"], [])

    def test_internal_word_loops_and_input_cancellation(self):
        out = evaluate({"n": 2, "factors": [[term(3, "e1", "e1"), term({"1": -3}, "e1")]]})
        self.assertEqual(out["result"], [])
        self.assertEqual(len(out["steps"][0]["input_cancelled"]), 1)
        self.assertEqual(out["steps"][0]["input_terms"][0]["word_loops"], 1)

    def test_explicit_diagram(self):
        out = evaluate({"n": 2, "factors": [[term(-2, [["T1","T2"], ["B1","B2"]]), term(3, "e1")]]})
        self.assertEqual(out["result"][0]["coefficient"], {"0": 1})

    def test_invalid_even_after_zero(self):
        for t in (term(True), term({"-1": 2}), term({"2": 1.5}), term({"02": 1}), term(0, "e2"),
                  {"word": "e1", "coefficient": 1}, {"word": []}):
            with self.subTest(t=t), self.assertRaisesRegex(ValueError, "和式 2 · 第 1 项"):
                evaluate({"n": 2, "factors": [[], [t]]})

    def test_noncommutative_order(self):
        base = [[term(1, "e1")], [term(1, "e2")]]
        forward = evaluate({"n": 3, "factors": base})["result"]
        reverse = evaluate({"n": 3, "factors": base[::-1]})["result"]
        self.assertNotEqual(forward, reverse)
