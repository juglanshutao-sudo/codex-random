"""Exercise the public CLI and decode its output without the reduction engine."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


def run(data, *options):
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "input.json"
        source.write_text(json.dumps(data), encoding="utf-8")
        return subprocess.run([sys.executable, str(HERE / "port_redex.py"), str(source),
                               *options], text=True, capture_output=True)


def problem(x=2, y=3, more=True):
    agents = {"Z": 0, "S": 1, "Add": 2}
    rules = [
        {"pair": ["Add", "Z"], "nodes": {}, "wires": [["L:1", "L:2"]]},
        {"pair": ["Add", "S"], "nodes": {"new": "S", "op": "Add"},
         "wires": [["L:1", "new:0"], ["new:1", "op:1"], ["op:2", "L:2"],
                   ["op:0", "R:1"]]}]
    nodes, wires, interface = {}, [], []
    def chain(prefix, count, plug):
        for k in range(count):
            node = f"{prefix}s{k}"
            nodes[node] = "S"
            wires.append([plug, node + ":0"])
            plug = node + ":1"
        nodes[prefix + "z"] = "Z"
        wires.append([plug, prefix + "z:0"])
    def addition(prefix, a, b):
        op = prefix + "add"
        nodes[op] = "Add"
        root = "@" + prefix
        interface.append(prefix)
        wires.append([root, op + ":1"])
        chain(prefix + "x", a, op + ":0")
        chain(prefix + "y", b, op + ":2")
    addition("a", x, y)
    if more:
        addition("b", 1, 1)
    return {"agents": agents, "rules": rules, "net": {
        "nodes": nodes, "interface": interface, "wires": wires, "loops": 0}}


def decode(net, name):
    peers = {a: b for wire in net["wires"] for a, b in (wire, wire[::-1])}
    port = peers["@" + name]
    count, seen = 0, set()
    while True:
        node, ix = port.split(":")
        assert ix == "0" and node not in seen
        seen.add(node)
        if net["nodes"][node] == "Z":
            return count
        assert net["nodes"][node] == "S"
        port = peers[node + ":1"]
        count += 1


def wire_set(net):
    return {tuple(sorted(w)) for w in net["wires"]}


def apply_trace(start, trace):
    nodes = dict(start["nodes"])
    wires = wire_set(start)
    loops = start.get("loops", 0)
    for step in trace:
        for name, kind in step["removed_nodes"].items():
            assert nodes.pop(name) == kind
        for name, kind in step["added_nodes"].items():
            assert name not in nodes
            nodes[name] = kind
        for a, b in step["removed_wires"]:
            wires.remove(tuple(sorted([a, b])))
        for a, b in step["added_wires"]:
            wire = tuple(sorted([a, b]))
            assert wire not in wires
            wires.add(wire)
        loops += step["new_loops"]
    return nodes, wires, loops


class ReducerTests(unittest.TestCase):
    def good(self, data, *options):
        r = run(data, *options)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_open_arithmetic_both_orders_and_trace(self):
        data = problem()
        first = []
        for strategy in ("left", "right"):
            out = self.good(data, "--strategy", strategy)
            self.assertEqual((out["status"], out["steps"]), ("normal", 5))
            net = out["net"]
            self.assertEqual([decode(net, k) for k in ("a", "b")], [5, 2])
            self.assertEqual(apply_trace(data["net"], out["trace"]),
                             (net["nodes"], wire_set(net), net["loops"]))
            first.append(out["trace"][0]["pair"])
        self.assertNotEqual(*first)

    def test_bounded_and_boundary_exact(self):
        data = problem(0, 0, False)
        self.assertEqual(self.good(data, "--steps", "0")["status"], "step-limit")
        self.assertEqual(self.good(data, "--steps", "1")["status"], "normal")
        self.assertEqual(self.good(data, "--nodes", "2")["status"], "node-limit")

    def test_wire_circle(self):
        data = {"agents": {"A": 1, "B": 1},
                "rules": [{"pair": ["A", "B"], "nodes": {}, "wires": [["L:1", "R:1"]]}],
                "net": {"nodes": {"x": "A", "y": "B"}, "interface": [],
                        "wires": [["x:0", "y:0"], ["x:1", "y:1"]]}}
        result = self.good(data)
        self.assertEqual(result["net"], {"nodes": {}, "interface": [], "wires": [], "loops": 1})

    def test_unmatched_pair(self):
        data = problem(0, 0, False)
        data["rules"] = []
        result = self.good(data)
        self.assertEqual(result["status"], "stuck")
        self.assertEqual(len(result["unmatched"]), 1)

    def test_invalid_wiring(self):
        original = problem()
        for where, wire in [("net", ["@a", "aadd:1"]), ("rule", ["L:0", "L:1"]),
                            ("net", ["axz:9", "aadd:1"])]:
            data = copy.deepcopy(original)
            part = data["net"] if where == "net" else data["rules"][0]
            part["wires"].append(wire)
            failure = run(data)
            self.assertEqual(failure.returncode, 2)
            self.assertIn("error", failure.stderr)
            self.assertNotIn("Traceback", failure.stderr)


if __name__ == "__main__":
    unittest.main()
