from pathlib import Path
import unittest

import knot


class ResidualBudget(unittest.TestCase):
    def test_fifteen_forced_and_paradox(self):
        source = (Path(__file__).resolve().parents[1] / "examples/residual.knot").read_text()
        data = knot.analysis(knot.read_circuit(source), {})
        self.assertEqual(data["classification"], "inconsistent")
        self.assertEqual((data["models"]["residual"], data["models"]["tested"]), (["x"], 2))
        self.assertEqual(data["models"]["count"], 0)

    def test_zero_and_exact_budget(self):
        src = knot.read_circuit("forced=1\na=a\nb=b")
        partial = knot.analysis(src, {}, 2)["models"]
        self.assertEqual(partial["count"], 4)
        self.assertEqual(partial["witnesses"][2], {"forced": 1, "a": 1, "b": 0})
        self.assertEqual(partial["tested"], 4)
        capped = knot.analysis(src, {}, 1)["models"]
        self.assertEqual((capped["exact"], capped["count"], capped["tested"]), (False, None, 0))
        determined = knot.analysis(knot.read_circuit("p=0\nq=NOT p"), {}, 0)["models"]
        self.assertEqual((determined["tested"], determined["witnesses"]), (1, [{"p": 0, "q": 1}]))

    def test_independent_two_valued_verification(self):
        # Supplying an invalid forced bit directly cannot become a returned model.
        circ = knot.read_circuit("forced=1\nx=x")
        m = knot.enumerate_models(circ, {"forced": 0, "x": None}, 1)
        self.assertEqual((m["tested"], m["count"]), (2, 0))


class ClosedWitness(unittest.TestCase):
    def test_each_edge_and_entry_of_multiple_components(self):
        circ = knot.read_circuit("a=b\nb=c\nc=a OR b\ns=s\nd=b OR (s AND 0)")
        data = knot.analysis(circ, {})
        self.assertEqual(data["feedback_components"], [["a", "b", "c"], ["s"]])
        self.assertEqual(data["cycles_by_entry"]["s"], ["s", "s"])
        self.assertEqual(data["blockers"]["d"], ["b"])
        for name, path in data["paths_to_feedback"].items():
            loop = data["cycles_by_entry"][path[-1]]
            self.assertEqual(path[0], name)
            self.assertGreaterEqual(len(loop), 2)
            self.assertEqual((loop[0], loop[-1]), (path[-1], path[-1]))
            self.assertEqual(len(set(loop[:-1])), len(loop) - 1)
            walk = path + loop[1:]
            for u, v in zip(walk, walk[1:]):
                self.assertIn(v, data["blockers"][u])
        self.assertIn("d → b → c → b", knot.render(data))


class InputConditions(unittest.TestCase):
    def test_neiroukh_figure_1(self):
        source = (Path(__file__).resolve().parents[1] / "examples/controlled-loop.knot").read_text()
        circuit = knot.read_circuit(source)
        summary = knot.conditions(circuit)
        expected = {(0, 0): [0, 0], (0, 1): [0, 1], (1, 0): [None, None], (1, 1): [1, 1]}
        for row in summary["rows"]:
            bits = row["inputs"]
            reference = expected[bits["a"], bits["b"]]
            data = knot.analysis(circuit, bits)
            self.assertEqual(list(data["values"].values()), reference)
            self.assertEqual(row["unresolved"], [] if reference[0] is not None else ["M", "N"])
        self.assertCountEqual(summary["maximal_constructive_conditions"], [{"a": 0}, {"b": 1}])

    def test_conditions_singletons_and_limits(self):
        # This feedback resolves exactly when a XOR b is 1.
        circ = knot.read_circuit("input a\ninput b\ng=(a AND NOT b) OR (b AND NOT a)\nx=x OR g")
        self.assertCountEqual(knot.conditions(circ)["maximal_constructive_conditions"],
                              [{"a": 1, "b": 0}, {"a": 0, "b": 1}])
        self.assertEqual(knot.conditions(knot.read_circuit("input a\nx=a"))["maximal_constructive_conditions"], [{}])
        self.assertEqual(knot.conditions(knot.read_circuit("x=x"))["maximal_constructive_conditions"], [])
        self.assertEqual(knot.conditions(knot.read_circuit("x=1"))["maximal_constructive_conditions"], [{}])
        src = "\n".join(f"input i{i}" for i in range(7)) + "\nx=x"
        with self.assertRaises(knot.CircuitError):
            knot.conditions(knot.read_circuit(src))
