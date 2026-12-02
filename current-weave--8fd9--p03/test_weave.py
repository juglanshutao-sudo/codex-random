import copy
import json
from fractions import Fraction as F
from pathlib import Path
import tempfile
import unittest

from bridge_probe import fixed_voltage_bridge
from cases import bridge, circuit, study_cases
from network import deletions, measure, parse_circuit
from weave import dump_json, run_study


class Verification(unittest.TestCase):
    def test_known_resistances(self):
        cases = {name: data for name, _, _, data in study_cases()}
        for name, expected in (("series", 5), ("parallel", F(6,5)), ("balanced", 1),
                               ("unbalanced", F(13,11)), ("pendant-loop", 5), ("floating", 2)):
            with self.subTest(name=name):
                self.assertEqual(measure(parse_circuit(cases[name]))["effective_ohm"], expected)

    def test_independent_bridge_probe(self):
        _, _, _, reff, cross, watts = fixed_voltage_bridge()
        c = parse_circuit(bridge(True))
        base = measure(c)
        self.assertEqual((base["effective_ohm"], base["current_A"]["cross"], base["dissipated_W"]),
                         (reff, cross, watts))
        cut = {x["edge"]: x for x in deletions(c, base)}
        self.assertEqual(cut["cross"]["delta_ohm"], F(6,5) - F(13,11))

    def test_balanced_bridge_and_path_tie(self):
        c = parse_circuit(bridge())
        base = measure(c)
        self.assertEqual(base["current_A"]["cross"], 0)
        self.assertEqual(base["shortest_ohm"], 2)
        self.assertTrue(base["path"] in (["upper-in", "upper-out"], ["lower-in", "lower-out"]))

    def test_reverse_terminals_and_edge_order(self):
        data = bridge(True)
        first = measure(parse_circuit(data))
        data["source"], data["sink"] = data["sink"], data["source"]
        data["edges"].reverse()
        other = measure(parse_circuit(data))
        self.assertEqual(first["effective_ohm"], other["effective_ohm"])
        self.assertEqual(first["current_A"], {k: -v for k,v in other["current_A"].items()})

    def test_open_and_detached_island(self):
        c = parse_circuit(circuit(["s","t","a","b"], [["stem","s","t",1],["leaf","t","a",2],
                                                         ["tail","a","b",3]]))
        self.assertEqual(measure(c, "stem")["status"], "open")
        other = measure(c, "leaf")
        self.assertEqual(other["effective_ohm"], 1)
        self.assertIsNone(other["voltage_V"]["a"])
        self.assertEqual(other["current_A"]["tail"], 0)

    def test_exact_weights_and_invalid_input(self):
        data = circuit(["s","t"], [["d","s","t","0.1"],["f","s","t","1/3"]])
        self.assertEqual(measure(parse_circuit(data))["effective_ohm"], F(1,13))
        for wrong in (0,-2,False,0.1,"NaN","1/0","1e999999999"):
            with self.subTest(wrong=wrong):
                d = copy.deepcopy(data)
                d["edges"][0][-1] = wrong
                with self.assertRaises(ValueError):
                    parse_circuit(d)
        data["edges"][0][0] = "f"
        with self.assertRaises(ValueError):
            parse_circuit(data)

    def test_reports_exact_fractions_larger_than_decimal_conversion_limit(self):
        numerator = 10**5100 + 7
        denominator = 10**5200 + 9
        value = F(-numerator, denominator)
        text = json.loads(dump_json({"delta": value}))["delta"]
        self.assertEqual(text, "-1" + "0" * 5099 + "7/1" + "0" * 5199 + "9")
        self.assertEqual(json.loads(dump_json(F(2))), "2")

    def test_recreate_grid(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            s = run_study(out)
            self.assertEqual(s["deletion_outcomes"], {"already_open": 1, "new_open": 28,
                                                       "increased": 219, "unchanged": 5})
            self.assertEqual((s["cases"], s["branches"], s["deletions"]), (27,253,253))
            self.assertTrue(s["H1_supported"] and s["H2_supported"] and s["invariants_supported"])
            self.assertEqual(json.loads((out/"summary.json").read_text()), s)
            self.assertEqual(len(json.loads((out/"circuits.json").read_text())), 27)


if __name__ == "__main__":
    unittest.main()
