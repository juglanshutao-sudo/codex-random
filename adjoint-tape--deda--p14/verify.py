"""Executable acceptance checks including an independent scalar loop oracle."""
import copy
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from tape import ProgramError, run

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
