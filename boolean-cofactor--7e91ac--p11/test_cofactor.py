import json
import math
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cofactor import Formula, analyze, diagram, spectrum
from spike import oracle_spectrum, oracle_widths


def graph_value(graph, assignment):
    node = graph["root"]
    rows = {item["id"]: item for item in graph["nodes"]}
    while node > 1:
        row = rows[node]
        node = row["high" if assignment[row["variable"]] else "low"]
    return node


class CofactorTests(unittest.TestCase):
    def test_every_three_variable_function_and_order(self):
        names = list("abc")
        for number in range(256):
            table = bytes((number >> i) & 1 for i in range(8))
            exact = oracle_spectrum(names, table)
            result = spectrum(names, table)
            self.assertEqual({(b["size"], b["peak"]): b["orders"] for b in result}, exact)
            for bin_ in result:
                widths = oracle_widths(names, table, bin_["example"])
                self.assertEqual((sum(widths), max(widths)), (bin_["size"], bin_["peak"]))
            for order in permutations(names):
                g = diagram(names, table, order)
                self.assertEqual(tuple(g["widths"]), oracle_widths(names, table, order))
                for row, expected in enumerate(table):
                    self.assertEqual(graph_value(g, {v: row >> i & 1 for i,v in enumerate(names)}), expected)

    def test_equality_spectrum(self):
        case = json.loads(Path("examples/equality.json").read_text())
        result = analyze(case)
        self.assertEqual(result["total_orders"], math.factorial(6))
        formula = Formula(case["expression"])
        exact = oracle_spectrum(formula.names, formula.truth(formula.names))
        self.assertEqual({(b["size"], b["peak"]): b["orders"] for b in result["joint_spectrum"]}, exact)
        self.assertEqual((result["selected"]["size"],result["minimum_size"]["size"]), (21, 9))
        assignment = result["comparison"]["witness"]["assignment"]
        self.assertEqual(graph_value(result["selected"], assignment), 0)
        self.assertEqual(assignment["a2"] ^ assignment["b2"], 1)
        self.assertEqual(result["comparison"]["differing_assignments"], 8)

    def test_precedence_and_disjoint_comparison(self):
        result = analyze({"expression":"a | b ^ c & ~d", "compare":"t"})
        for row in range(16):
            a,b,c,d = [(row >> j) & 1 for j in range(4)]
            self.assertEqual(graph_value(result["selected"], dict(a=a,b=b,c=c,d=d)), a | (b ^ (c & (1-d))))
        self.assertEqual((result["total_orders"],result["comparison"]["rows"],result["comparison"]["differing_assignments"]), (24,32,16))

    def test_empty_order_dead_levels_and_equivalence(self):
        r = analyze({"expression":"1","compare":"a | ~a"})
        self.assertEqual((r["total_orders"],r["selected"]["root"],r["selected"]["peak"]), (1,1,0))
        self.assertTrue(r["comparison"]["equivalent"])
        r = analyze({"expression":"(a & ~a) | b","order":["a","b"]})
        self.assertEqual(r["selected"]["widths"], [0,1])
        self.assertEqual(r["minimum_size"]["attaining_orders"], 2)
        r = analyze(json.loads(Path("examples/mux.json").read_text()))
        self.assertTrue(r["comparison"]["equivalent"])

    def test_invalid_cases(self):
        for case in ([], {"expression":"a","order":[True]}, {"expression":"a","order":[]},
                     {"expression":"a | b","order":["a","a"]}, {"expression":"x()"},
                     {"expression":"False"}, {"expression":"a == b"}, {"expression":"2"},
                     {"expression":"a","compare":None}, {"expression":"|".join("abcdefghij")}):
            with self.subTest(case=case), self.assertRaises(ValueError):
                analyze(case)

    def test_cli_rejects_duplicate_and_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "case.json")
            for contents in ('{"expression":"1","expression":"0"}', '[', '{"expression":"a + b"}'):
                path.write_text(contents)
                proc = subprocess.run([sys.executable,"-B","cofactor.py",str(path)], capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, b"")
                self.assertNotIn(b"Traceback", proc.stderr)
