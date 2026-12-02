"""Executable acceptance checks including an independent scalar loop oracle."""
import copy
import json
import math
import subprocess
import sys
import tempfile
from unittest.mock import patch
import unittest
from pathlib import Path

import numpy as np

from tape import ProgramError, run, local_contributions

BASE = Path(__file__).resolve().parent


def example(name):
    return json.loads((BASE / "examples" / (name + ".json")).read_text())


def node(name, op, *args, **fields):
    return dict(id=name, op=op, args=list(args), **fields)


class Semantics(unittest.TestCase):
    def test_signed_seed_and_trace(self):
        data = example("branches")
        result = run(data)
        self.assertEqual(result["gradients"], {"x": [[26], [-19]], "b": [5, 3, -1]})
        self.assertTrue(result["check"]["passed"])
        square = result["trace"][2]
        self.assertEqual([e["parent"] for e in square["edges"]], ["z", "z"])
        self.assertEqual(square["edges"][0]["after"], square["edges"][1]["before"])
        add = result["trace"][-1]
        self.assertEqual([e["sum_axes"] for e in add["edges"]], [[1], [0]])

    def test_multiple_seeds_and_dead_input(self):
        data = example("branches")
        data["inputs"]["dead"] = [100]
        first = run(data)
        data["seed"] = [-2, 1]
        second = run(data)
        self.assertEqual(second["gradients"]["dead"], [0])
        for n in data["inputs"]:
            np.testing.assert_array_equal(np.negative(first["gradients"][n]), second["gradients"][n])
        data["output"], data["seed"] = "x", [[1], [0]]
        out = run(data)
        self.assertEqual(out["trace"], [])
        self.assertEqual(out["gradients"]["b"], [0, 0, 0])

    def test_nonlinear_scalar_oracle(self):
        # x[i,0,k] and b[j,0] jointly produce [i,j,k]. Explicit loops
        # use neither library broadcasting nor derivative code from tape.py.
        rng = np.random.default_rng(1401)
        worst = 0.
        for trial in range(32):
            ni, nj, nk = map(int, rng.integers(1, 5, size=3))
            x = rng.normal(size=(ni, 1, nk))
            b = rng.normal(size=(nj, 1))
            seed = rng.normal(size=(ni, nk))
            data = dict(inputs=dict(x=x.tolist(), b=b.tolist()), nodes=[
                node("z", "add", "x", "b"), node("s", "sin", "z"),
                node("t", "tanh", "z"), node("p", "mul", "s", "t"),
                node("d", "sub", "p", "z"), node("o", "sum", "d", axis=1)],
                output="o", seed=seed.tolist(),
                direction=dict(x=rng.normal(size=x.shape).tolist(), b=rng.normal(size=b.shape).tolist()))
            report = run(data)
            gx, gb, y = np.zeros_like(x), np.zeros_like(b), np.zeros_like(seed)
            for i, j, k in np.ndindex(ni, nj, nk):
                z = float(x[i, 0, k] + b[j, 0])
                s, c, t = math.sin(z), math.cos(z), math.tanh(z)
                y[i, k] += s * t - z
                grad = seed[i, k] * (c*t + s*(1-t*t) - 1)
                gx[i, 0, k] += grad
                gb[j, 0] += grad
            for actual, expected in [(report["gradients"]["x"], gx), (report["gradients"]["b"], gb),
                                     (report["forward"][-1]["value"], y)]:
                worst = max(worst, np.max(np.abs(actual - expected)))
            self.assertTrue(report["check"]["passed"], trial)
        self.assertLess(worst, 1e-12)
        print(f"32 nonlinear graphs, max absolute oracle discrepancy {worst:.3g}")

    def test_scalar_empty_and_zero_seed(self):
        base = dict(inputs={"x": [], "b": 2}, nodes=[node("y", "mul", "x", "b")],
                    output="y", seed=[])
        self.assertEqual(run(base)["gradients"], {"x": [], "b": 0})
        base = example("scalar")
        self.assertTrue(run(base)["check"]["passed"])
        base["seed"] = 0
        self.assertEqual(run(base)["gradients"], {"x": [0, 0], "b": 0})

    def test_cli_roundtrip_and_errors(self):
        cmd = [sys.executable, "-B", str(BASE / "run.py"), str(BASE / "examples/branches.json")]
        p = subprocess.run(cmd + ["--seed", "[0,1]", "--json"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p.stdout)["gradients"]["b"], [9, 7, 3])
        p = subprocess.run(cmd + ["--seed", "1"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("seed", p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_strict_json_and_replay_overrides(self):
        with tempfile.TemporaryDirectory() as folder:
            graph = Path(folder) / "graph.json"
            cmd = [sys.executable, "-B", str(BASE / "run.py"), str(graph), "--json"]
            invalid = [
                ('{"inputs":{"x":2,"x":4},"output":"x","nodes":[]}', [], "重复"),
                ('{"inputs":{"x":[1,true]},"nodes":[],"output":"x","seed":[1,1]}', [], "布尔"),
                (json.dumps(example("branches")), ["--direction", '{"b":[1,2,3],"b":[0,0,1]}'], "重复"),
                (json.dumps(example("branches")), ["--direction", '{"x":[[1],[false]]}'], "布尔"),
                (json.dumps(example("branches")), ["--seed", "[true,1]"], "布尔"),
            ]
            for source, extra, expected in invalid:
                graph.write_text(source)
                p = subprocess.run(cmd + extra, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn(expected, p.stderr)
            graph.write_text(json.dumps(example("branches")))
            def checked(*opts):
                p = subprocess.run(cmd + list(opts), capture_output=True, text=True, check=True)
                return json.loads(p.stdout)
            first = checked("--direction", '{"b":[1,0,-1]}', "--step", "0.0002", "--seed", "[3,-4]")
            info = first["check"]
            self.assertEqual(info["direction"], {"x":[[0],[0]], "b":[1,0,-1]})
            second = checked("--direction", json.dumps(info["direction"]), "--step", str(info["step"]),
                             "--seed", json.dumps(first["seed"]))
            self.assertEqual(first, second)

    def test_full_jacobian_by_index(self):
        data = example("contrasting-rows")
        audit = run(data, jacobian=True)["jacobian"]
        self.assertEqual(audit["shape"], [6, 10])
        for row, (i, k) in enumerate(audit["rows"]):
            x = data["inputs"]["x"][i][0][0]
            b = data["inputs"]["b"]
            ds = sum((a[k]-x)**2 + (a[k]-x) for a in b)
            slope = [2 * (2*(a[k]-x)+1) for a in b]
            for col, coord in enumerate(audit["columns"]):
                idx = coord["index"]
                expected = 0.
                if coord["input"] == "x" and idx[0] == i:
                    expected = -sum(slope)
                elif coord["input"] == "b" and idx[1] == k:
                    expected = slope[idx[0]]
                elif coord["input"] == "s":
                    expected = ds
                self.assertEqual(audit["reverse"][row][col], expected)
                self.assertAlmostEqual(audit["centered"][row][col], expected, places=7)
        self.assertTrue(audit["passed"])
        print(f"full 6x10 Jacobian, worst difference {audit['max_error']:.3g} at {audit['worst']}")

    def test_projection_can_hide_a_wrong_rule(self):
        data = dict(inputs={"x":2,"b":3}, nodes=[node("y","add","x","b")],
                    output="y", direction={"x":1,"b":1})
        def broken_rule(step, values, bar):
            if step.op == "add":
                return [2*bar, 0*bar]
            return local_contributions(step, values, bar)
        with patch("tape.local_contributions", broken_rule):
            report = run(data, jacobian=True)
        self.assertTrue(report["check"]["passed"])
        self.assertEqual(report["jacobian"]["failed"], [[0,0], [0,1]])
        print("deliberate wrong add rule: directional pass, Jacobian failed coordinates [[0, 0], [0, 1]]")

    def test_jacobian_size_and_rounding(self):
        for n in (17, 25):
            data = dict(inputs={"x":[1]*n}, nodes=[], output="x", seed=[1]*n)
            with self.assertRaisesRegex(ProgramError, "最多"):
                run(data, jacobian=True)
        with self.assertRaisesRegex(ProgramError, "不可区分"):
            run(dict(inputs={"x":1}, nodes=[], output="x"), step_size=1e-24, jacobian=True)
        empty = run(dict(inputs={"x":[]}, nodes=[], output="x", seed=[]), jacobian=True)
        self.assertEqual(empty["jacobian"]["shape"], [0,0])
        self.assertIsNone(empty["jacobian"]["worst"])

    def test_rejections(self):
        base = example("branches")
        for edit, expected in [
            (lambda d: d.pop("seed"), "seed"),
            (lambda d: d.update(seed=[1]), "seed"),
            (lambda d: d.update(direction={"x": 1}), "direction.x"),
            (lambda d: d.update(direction={"other": 0}), "other"),
            (lambda d: d["inputs"].update(x=[[1, 2], [3, 4]]), "z"),
            (lambda d: d["inputs"].update(x=[[1], [1,2]]), "x"),
            (lambda d: d["nodes"][0].update(args=["z","x"]), "z"),
            (lambda d: d["nodes"][0].update(id="x"), "id"),
            (lambda d: d["nodes"][-1].update(axis=-3), "axis"),
            (lambda d: d["inputs"].update(b=float("nan")), "b"),
            (lambda d: d["nodes"][0].update(axis=1), "axis"),
        ]:
            data = copy.deepcopy(base)
            edit(data)
            with self.assertRaisesRegex(ProgramError, expected):
                run(data)
        with self.assertRaises(ProgramError):
            run(base, -1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
