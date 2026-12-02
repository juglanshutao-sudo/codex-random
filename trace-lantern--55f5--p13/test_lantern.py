import json
import subprocess
import sys
import unittest
from pathlib import Path

from lantern import analyze, load_trace
from logic import parse


class LanternTests(unittest.TestCase):
    def test_precedence(self):
        for formula, expected in [
            ("a U b U c", "(a U (b U c))"), ("a -> b -> c", "(a -> (b -> c))"),
            ("a | b & c U ! d -> e", "((a | (b & (c U ! d))) -> e)"),
            ("Gx & G (x | y)", "(Gx & G (x | y))"),
            ("(a -> b) -> c", "((a -> b) -> c)"),
        ]:
            nodes, root = parse(formula)
            self.assertEqual(nodes[root].text, expected)

    def test_invalid_formulas(self):
        for sample in ("", "a b", "()", "(a", "a)", "a|", "->q", "b@a", "q !", "U p"):
            with self.subTest(sample=sample), self.assertRaisesRegex(ValueError, "column"):
                parse(sample)
        with self.assertRaisesRegex(ValueError, "512"):
            parse("!" * 512 + "p")

    def test_external_schema(self):
        for sample in ([], {}, [None], [{}], [{"holds": "p"}], [{"holds": [3]}],
                       [{"hold": []}], [{"holds": ["U"]}], [{"label": 9, "holds": []}]):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                load_trace(sample)

    def test_end_and_guard(self):
        end = [{"holds": []}]
        self.assertEqual(analyze("X true", end)["explanation"][0]["rule"], "no-successor")
        self.assertTrue(analyze("! X true", end)["value"])
        self.assertTrue(analyze("false U true", end)["value"])
        self.assertEqual(analyze("true U false", end)["explanation"][0]["rule"], "until-goal-missing")

    def test_first_focus_requires_earlier_observations(self):
        for formula, history, expected in [
            ("G p", [["p"],["p"],[]], [True,True,False]),
            ("F p", [[],[],["p"]], [False,False,True]),
        ]:
            report = analyze(formula, [{"holds": h} for h in history], proof=True)
            atoms = {s["at"]: s["value"] for s in report["explanation"] if s["rule"].startswith("atom-")}
            self.assertEqual([atoms[i] for i in range(3)], expected)
            self.assertEqual(report["explanation"][0]["focus"], 2)

    def test_full_nested_diagnosis(self):
        data = json.loads(Path("examples/retry.json").read_text())
        result = analyze("G (request -> (pending U ack))", data, proof=True, table=True)
        self.assertFalse(result["value"])
        first = result["explanation"][0]
        implication = next(step for step in result["explanation"] if step["rule"] == "implication" and step["at"] == 2)
        until = next(step for step in result["explanation"] if step["rule"] == "until-guard-broken" and step["at"] == 2)
        self.assertEqual((first["focus"], until["focus"]), (2, 3))
        self.assertEqual([edge["value"] for edge in implication["children"]], [True, False])
        for row in result["table"]:
            for i, truth in enumerate(row["values"]):
                self.assertEqual(analyze(result["formula"], data, row["at"], i)["value"], truth)

    def test_shared_nodes(self):
        nodes, root = parse("G p & F p")
        self.assertEqual(sum(x.text == "p" for x in nodes), 1)
        trace = [{"holds": ["p"]}] * 4000
        result = analyze("G p & F p", trace, proof=True)
        self.assertEqual(len(result["explanation"]), 4003)

    def test_cli_contract(self):
        for formula, data, code in [
            ("F q", '[{"holds":["q"]}]', 0), ("X q", '[{"holds":["q"]}]', 1),
            ("X q", '[]', 2), ("q", '[{"holds":[],"holds":["q"]}]', 2)]:
            result = subprocess.run([sys.executable, "-B", "lantern.py", formula, "-", "--json"],
                                    input=data, capture_output=True, text=True)
            self.assertEqual(result.returncode, code)
            if code in (0, 1):
                self.assertEqual(json.loads(result.stdout)["value"], code == 0)
            else:
                self.assertTrue(result.stderr.startswith("input error: "))


if __name__ == "__main__":
    unittest.main()
