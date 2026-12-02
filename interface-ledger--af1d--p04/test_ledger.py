import csv
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal, localcontext
from pathlib import Path

import ledger
from quadrature import METHODS, gl2, integrate

EVIDENCE = Path(__file__).with_name("evidence")


class QuadratureChecks(unittest.TestCase):
    def test_integrals_on_translated_panel(self):
        for n in range(4):
            a, b = -0.73, 0.39
            exact = (b**(n+1) - a**(n+1)) / (n+1)
            self.assertAlmostEqual(gl2(lambda x: x**n, a, b), exact, places=15)

    def test_unrepresentable_open_panel_rejected(self):
        from math import nextafter
        for point in (nextafter(1.0, 0.0), 1 - 2**-52):
            for method in ("aligned-adaptive", "aligned-uniform"):
                with self.assertRaisesRegex(ValueError, "interior nodes"):
                    integrate(lambda x: float(x > point), method, 140, point)

    def test_true_calls_and_partition(self):
        for b in (12, 20, *ledger.BUDGETS):
            for method in METHODS:
                nodes = []
                def f(x):
                    nodes.append(x)
                    return math.exp(x)
                result = integrate(f, method, b, .173)
                self.assertEqual(b, len(nodes))
                self.assertEqual(result.calls, len(set(nodes)))
                self.assertTrue(all(0 < x < 1 for x in nodes))
                if result.panels:
                    self.assertEqual(result.panels[0].left, 0)
                    self.assertEqual(result.panels[-1].right, 1)
                    for left, right in zip(result.panels, result.panels[1:]):
                        self.assertEqual(left.right, right.left)
                    self.assertEqual(len(result.panels), 2+(b-12)//8)
                    self.assertAlmostEqual(result.estimate, math.e-1, delta=1e-4)

    def test_each_split_selected_largest_disagreement(self):
        f, _ = ledger.profile(.351, .25)
        result = integrate(f, "aligned-adaptive", 140, .351)
        leaves = [(0, .351), (.351, 1)]
        for saved in result.splits:
            def key(ab):
                a, b = ab
                mid = (a+b)/2
                return abs(gl2(f, a, mid)+gl2(f, mid, b)-gl2(f, a, b)), b-a, -a
            a, b = max(leaves, key=key)
            self.assertEqual((saved.left, saved.right), (a,b))
            leaves.remove((a,b))
            mid = (a+b)/2
            leaves.extend([(a,mid), (mid,b)])
        self.assertEqual(sorted(leaves), [(p.left,p.right) for p in result.panels])

    def test_step_endpoint_and_affine_jump(self):
        c = .371
        def step(x):
            self.assertNotEqual(x, c)
            return float(x > c)
        f, exact = ledger.profile(c, 1)
        for method in ("aligned-adaptive", "aligned-uniform"):
            for b in (12, 44, 268):
                self.assertAlmostEqual(integrate(step, method, b, c).estimate, 1-c, places=14)
                self.assertAlmostEqual(integrate(f, method, b, c).estimate, exact, places=14)

    def test_hint_shifts_grid_never_truth(self):
        for method in METHODS:
            r, _ = ledger.evaluate(.371, .5, 140, 0, method)
            s, _ = ledger.evaluate(.371, .5, 140, 1/128, method)
            self.assertEqual(r["exact"], s["exact"])
            if method in ("adaptive", "uniform"):
                self.assertEqual(r["estimate"], s["estimate"])

    def test_invalid_inputs(self):
        for m, b, h in (("bad", 44, .2), ("uniform", 13, .2), ("adaptive", 4, .2),
                        ("adaptive", 12, math.nan), ("aligned-adaptive", 12, 1)):
            with self.assertRaises(ValueError):
                integrate(math.cos, m, b, h)
        for c, p in ((-1,.5), (.5,0), (math.nan, 1)):
            with self.assertRaises(ValueError):
                ledger.profile(c, p)
        with self.assertRaises(ValueError):
            integrate(lambda x: math.inf, "uniform", 12, .2)

    def test_saved_independent_decimal_oracle(self):
        # Independently integrate two monomials with 50-digit square roots.
        with (EVIDENCE / "primary.csv").open() as file, localcontext() as ctx:
            ctx.prec = 50
            rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 1248)
            for r in rows:
                c = Decimal.from_float(float(r["center"]))
                p = Decimal(r["power"])
                def primitive(length):
                    root = length.sqrt()
                    if p == Decimal(".25"):
                        return length * root.sqrt() * 4 / 5
                    if p == Decimal(".5"):
                        return length * root * 2 / 3
                    return length * length * root * 2 / 5
                exact = primitive(c) + primitive(1-c) + Decimal(".7") * (1-c)
                self.assertAlmostEqual(float(r["exact"]), float(exact), delta=5e-16)
                self.assertEqual(float(r["error"]), abs(float(r["estimate"])-float(r["exact"])))
                self.assertEqual(r["budget"], r["calls"])

    def test_ties_and_rejection(self):
        paired = ledger.compare({1:0, 2:1, 3:2}, {1:0, 2:2, 3:1})
        self.assertEqual([paired[k] for k in ("wins", "ties", "losses")], [1, 1, 1])
        rows, shifted = ledger.primary_rows(), ledger.sensitivity_rows()
        for r in rows:
            if r["method"] == "aligned-adaptive":
                r["error"] = 1
        self.assertFalse(ledger.summary(rows, shifted)["supported"])

    def test_repeatable_artifacts(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            out = Path(directory)
            ledger.run(out)
            self.assertEqual(len(list(out.iterdir())), 5)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (EVIDENCE/path.name).read_bytes())
            trace = json.loads((out/"trace.json").read_text())
            self.assertEqual(len(trace["splits"]), 16)


if __name__ == "__main__":
    unittest.main()
