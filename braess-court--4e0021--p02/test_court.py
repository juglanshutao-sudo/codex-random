import copy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys
import unittest
from fractions import Fraction as F

from court import compare, read_network
from lab import study, update


ROOT = Path(__file__).resolve().parent


class TrafficAssignment(unittest.TestCase):
    def setUp(self):
        self.doc = read_network(ROOT / "fixtures" / "diamond.json")

    def test_json_numbers_stay_numeric_in_labels_and_costs(self):
        source = (ROOT / "fixtures" / "parallel.json").read_text()
        original = json.loads(source)
        original["demand"] = .125
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(json.dumps(original))
            self.assertEqual(F(read_network(path)["demand"]), F(1, 8))
            for obj, key in [(original, "source"), (original, "sink"), (original, "shortcut"),
                             *[(original["edges"][0], k) for k in ("id", "from", "to")]]:
                saved = obj[key]
                obj[key] = 1.25
                path.write_text(json.dumps(original))
                with self.assertRaisesRegex(ValueError, "nonempty string"):
                    compare(read_network(path))
                obj[key] = saved

    def test_published_witness(self):
        data = compare(self.doc)
        self.assertEqual(data["before"]["wardrop"]["mean_time"], F(3, 2))
        self.assertEqual(data["after"]["wardrop"]["mean_time"], F(2))
        self.assertEqual(data["before"]["optimal"]["mean_time"], F(3, 2))
        self.assertEqual(data["after"]["optimal"]["mean_time"], F(3, 2))
        self.assertEqual(data["after"]["price_of_anarchy"], F(4, 3))

    def test_improvement_at_low_demand(self):
        data = compare(update(self.doc, F(1, 8), 0))
        self.assertEqual(data["mean_equilibrium_change"], F(-13, 16))

    def test_unused_expensive_route(self):
        data = compare(update(self.doc, 1, 10))
        paths = data["after"]["wardrop"]["routes"]
        bridge = next(p for p in paths if "bridge" in p["edges"])
        self.assertEqual(bridge["flow"], 0)
        self.assertGreater(bridge["gap_to_minimum"], 0)
        self.assertEqual(data["effect"], "neutral")

    def test_pigou_marginal_cost_split(self):
        doc = read_network(ROOT / "fixtures" / "parallel.json")
        data = compare(doc)
        self.assertEqual(data["after"]["wardrop"]["mean_time"], 1)
        self.assertEqual(data["after"]["optimal"]["mean_time"], F(3, 4))
        self.assertEqual(data["after"]["optimal"]["edge_flows"]["bypass"], F(1, 2))

    def test_tied_zero_cost_parallel_paths(self):
        doc = read_network(ROOT / "fixtures" / "parallel.json")
        for edge in doc["edges"]:
            edge.update(base=0, slope=0)
        data = compare(doc)
        self.assertIsNone(data["after"]["price_of_anarchy"])
        for kind in ("wardrop", "optimal"):
            self.assertEqual(data["after"][kind]["mean_time"], 0)
            self.assertEqual(data["after"][kind]["flow_residual"], 0)

    def test_edge_order_does_not_change_link_cost_metrics(self):
        reverse = copy.deepcopy(self.doc)
        reverse["edges"].reverse()
        for phase in ("before", "after"):
            self.assertEqual(compare(self.doc)[phase]["price_of_anarchy"],
                             compare(reverse)[phase]["price_of_anarchy"])

    def test_cost_equivalence_and_conservation(self):
        doc = update(self.doc, F(5, 8), F(1, 4))
        data = compare(doc)
        for phase in ("before", "after"):
            for kind in ("wardrop", "optimal"):
                result = data[phase][kind]
                nodes = {}
                for e in doc["edges"]:
                    flow = result["edge_flows"].get(e["id"], 0)
                    nodes[e["from"]] = nodes.get(e["from"], 0) + flow
                    nodes[e["to"]] = nodes.get(e["to"], 0) - flow
                self.assertEqual(nodes, {"S": F(5, 8), "U": 0, "T": F(-5, 8), "L": 0})
                self.assertEqual(sum(p["flow"] * p["actual_time"] for p in result["routes"]),
                                 result["total_time"])
                self.assertEqual(result["complementarity_gap"], 0)

    def test_full_grid_oracle(self):
        rows = list(study())  # study verifies each analytic result and certificate
        self.assertEqual(len({(r["demand"], r["shortcut_cost"]) for r in rows}), 312)
        self.assertEqual({r["effect"] for r in rows}, {"neutral", "harm", "benefit"})

    def test_input_errors(self):
        for patch in ({"source": "T"}, {"demand": 0}, {"demand": "1/0"},
                      {"demand": True}, {"shortcut": "missing"}, {"source": "detached"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                compare(dict(self.doc, **patch))
        for key, value in (("base", -1), ("slope", -2), ("id", "bridge")):
            broken = copy.deepcopy(self.doc)
            broken["edges"][0][key] = value
            with self.assertRaises(ValueError):
                compare(broken)

    def test_route_limit(self):
        doc = read_network(ROOT / "fixtures" / "parallel.json")
        doc["edges"].extend(dict(doc["edges"][0], id=str(i)) for i in range(7))
        with self.assertRaisesRegex(ValueError, "eight-simple-route"):
            compare(doc)

    def test_cli_rejects_bad_cost(self):
        p = subprocess.run([sys.executable, str(ROOT / "lab.py"), "compare", "--cost", "bad"],
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("finite rational", p.stderr)
        self.assertEqual(p.stdout, "")

    def test_cli_json_from_other_directory(self):
        p = subprocess.run([sys.executable, str(ROOT / "lab.py"), "compare", "--json"],
                           text=True, capture_output=True, cwd="/tmp", check=True)
        self.assertEqual(json.loads(p.stdout)["after"]["price_of_anarchy"], "4/3")


if __name__ == "__main__":
    unittest.main()
