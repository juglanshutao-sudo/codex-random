import copy
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from hydraulics import audit, basis, adjacency, tree, validate, solve
from loop_head import main, read

HERE = Path(__file__).resolve().parent


def example(name):
    return read(HERE / "examples" / (name + ".json"))


def first(model):
    return solve(model)["components"][0]


class HydraulicChecks(unittest.TestCase):
    def test_parallel_path_oracle_and_edit(self):
        # Energy and continuity imply qA/qB = sqrt(rB/rA).
        for demand, r in [(9, 4), (-5, 4), (9, 1), (0, 0.5)]:
            m = example("fork")
            m["nodes"][-1]["demand"] = demand
            m["edges"][2]["r"] = m["edges"][3]["r"] = r
            c = first(m)
            qa = demand / (1+math.sqrt(1/r))
            self.assertTrue(c["passed"])
            self.assertAlmostEqual(c["edges"][0]["flow_L_s"], qa)
            self.assertAlmostEqual(c["edges"][3]["flow_L_s"], -(demand-qa))
            self.assertAlmostEqual(c["nodes"][-1]["head_m"], 100-2*qa*abs(qa))
            self.assertEqual(len(c["loops"]), 1)

    def test_two_reservoirs_with_zero_bridge(self):
        c = first(example("bridge"))
        self.assertTrue(c["passed"])
        self.assertEqual(len(c["loops"]), 2)
        for n, h in zip(c["nodes"], [60, 56, 56, 52]):
            self.assertAlmostEqual(n["head_m"], h)
        for edge, q in zip(c["edges"], [2, 0, 2, -2, 2]):
            self.assertAlmostEqual(edge["flow_L_s"], q)
        self.assertAlmostEqual(c["nodes"][-1]["reservoir_supply_L_s"], -4)

    def test_disconnected_status_and_floating_gauge(self):
        r = solve(example("islands"))
        self.assertTrue(r["disconnected"])
        clean, floating, infeasible = r["components"]
        self.assertEqual([p["status"] for p in r["components"]], ["solved", "relative", "infeasible"])
        self.assertEqual(floating["edges"][0]["flow_L_s"], -3)
        self.assertEqual(floating["nodes"][1]["head_m"], -18)
        self.assertNotIn("edges", infeasible)

    def test_parallel_edges(self):
        m = {"nodes": [{"id": "R", "head": 7}, {"id": "T", "demand": 3}],
             "edges": [{"id": "x", "from": "R", "to": "T", "r": 1},
                       {"id": "y", "from": "T", "to": "R", "r": 4}]}
        c = first(m)
        self.assertTrue(c["passed"])
        self.assertAlmostEqual(c["edges"][1]["flow_L_s"], -1)

    def test_independent_manufactured_heads(self):
        # Pick heads first, derive demands directly by inverting the pipe law.
        hh = [80, 71, 69, 65, 61, 58, 51]
        links = [(0,1),(0,2),(1,2),(1,3),(2,4),(3,4),(3,5),(4,5),(6,5),(4,6),(6,2)]
        m = {"nodes": [], "edges": []}
        net = [0.]*len(hh)
        expected = []
        for i, (a, b) in enumerate(links):
            r = 1 + i % 3
            q = math.copysign(math.sqrt(abs(hh[a]-hh[b])/r), hh[a]-hh[b])
            net[a] -= q
            net[b] += q
            expected.append(q)
            m["edges"].append({"id": str(i), "from": str(a), "to": str(b), "r": r})
        for i, h in enumerate(hh):
            m["nodes"].append({"id": str(i), **({"head": h} if i in (0, 6) else {"demand": net[i]})})
        c = first(m)
        self.assertTrue(c["passed"])
        for n,h in zip(c["nodes"], hh):
            self.assertAlmostEqual(n["head_m"], h, places=7)
        for e,q in zip(c["edges"], expected):
            self.assertAlmostEqual(e["flow_L_s"], q, places=7)

    def test_audit_recomputes_laws(self):
        m = example("fork")
        nodes, edges = validate(m)
        c = first(m)
        heads = {n["id"]: n["head_m"] for n in c["nodes"]}
        flows = {e["id"]: e["flow_L_s"] for e in c["edges"]}
        cycles = basis(tree(adjacency(nodes,edges),"R"), edges)
        flows["TB"] += .1
        bad = audit(nodes, edges, heads, flows, cycles)
        self.assertFalse(bad["passed"])
        self.assertGreater(abs(bad["loops"][0]["closure_m"]), 1)
        self.assertAlmostEqual(bad["max_mass_error_L_s"], .1)
        flows["TB"] -= .1
        heads["R"] += 1
        bad = audit(nodes, edges, heads, flows, cycles)
        self.assertFalse(bad["passed"])
        self.assertAlmostEqual(bad["nodes"][0]["fixed_head_error_m"], 1)

    def test_input_errors(self):
        for update in [{"r": 0}, {"r": float("nan")}, {"r": True}, {"to": "missing"}, {"id": "AT"}]:
            m = example("fork")
            m["edges"][0].update(update)
            with self.assertRaises(ValueError):
                solve(m)
        m = example("fork")
        m["nodes"][0]["demand"] = 9
        with self.assertRaises(ValueError):
            solve(m)

    def test_cli_and_output(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            p = Path(d) / "out.json"
            self.assertEqual(main([str(HERE / "examples/fork.json"), "--json", str(p)]), 0)
            self.assertTrue(json.loads(p.read_text())["absolute_solution"])
            self.assertEqual(main([str(HERE / "examples/islands.json"), "--json", str(p)]), 2)
            p.write_text('{"nodes":[],"nodes":[]}')
            self.assertEqual(main([str(p)]), 1)
            self.assertEqual(main([str(p), "--json", str(p)]), 1)


if __name__ == "__main__":
    unittest.main()
