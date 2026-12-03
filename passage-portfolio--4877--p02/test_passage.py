import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

from passage import Barrier, River, budget_curve, exhaustive, optimize, path_scorer
from plan import read_river, report

HERE = Path(__file__).resolve().parent


class PassageTests(unittest.TestCase):
    def test_closed_pair_by_hand(self):
        # weights 2,3 yield diagonal 13; cross-terms add 12p.
        river = River(("A", "B"), (2, 3), (Barrier("bridge", 0, 1, Fraction(1, 4), 3),))
        self.assertEqual(river.index(optimize(river, 2).total), 64)
        self.assertEqual(river.index(path_scorer(river)(1)), 100)
        self.assertEqual(report(river, 3, True)["exact"]["ids"], ["bridge"])

    def test_positive_gain_below_display_precision(self):
        a = 10**16
        river = River(("small", "large"), (1, a), (Barrier("pass", 0, 1, Fraction(0), 1),))
        r = report(river, 1, True)
        self.assertEqual(r["exact"]["gain_points"], 0)
        self.assertEqual(Fraction(r["exact"]["gain_points_exact"]), Fraction(200*a, (a+1)**2))
        self.assertLess(Fraction(r["baseline_dci_exact"]), Fraction(r["oracle_dci_exact"]))

    def test_singleton_and_ties(self):
        single = River(("origin",), (1,), ())
        answer = report(single, 0, True)
        self.assertEqual(answer["exact"]["dci"], 100)
        self.assertIsNone(answer["lost_gain_fraction"])
        fork = River(("A","B","C"), (1,1,1),
                     (Barrier("second", 0, 1, Fraction(0), 1),
                      Barrier("first", 0, 2, Fraction(0), 1)))
        self.assertEqual(report(fork, 1, True)["greedy"]["ids"], ["first"])

    def test_normal_entry_and_witness(self):
        for case, expected in (("evidence/witness.json", "evidence/witness-plan.json"),
                               ("examples/fork.json", "evidence/fork-plan.json")):
            run = subprocess.run([sys.executable, "-B", str(HERE / "plan.py"), str(HERE / case),
                                  "--verify"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(run.stdout), json.loads((HERE / expected).read_text()))

    def test_budget_breakpoints_against_oracle(self):
        river, _ = read_river(HERE / "evidence/witness.json")
        score = path_scorer(river)
        cap = sum(e.cost for e in river.edges)
        curve = list(budget_curve(river, cap))
        self.assertEqual(curve[0].cost, 0)
        self.assertTrue(all(x.cost < y.cost and x.total < y.total for x, y in zip(curve, curve[1:])))
        for budget in range(cap + 1):
            point = max((p for p in curve if p.cost <= budget), key=lambda p: p.cost)
            self.assertEqual(point.total, exhaustive(river, budget, score)[0])
            self.assertEqual(point.total, score(point.mask))

    def test_invalid_inputs(self):
        original = json.loads((HERE / "examples/fork.json").read_text())
        def change(section, key, value):
            data = json.loads(json.dumps(original))
            target = data["barriers"][0] if section == "edge" else data
            target[key] = value
            return json.dumps(data)
        invalid = [
            "{", '{"reaches":{},"reaches":{},"budget":0,"barriers":[]}',
            change("root", "budget", -1), change("root", "budget", True),
            change("root", "barriers", []), change("edge", "passage", 1.1),
            change("edge", "passage", float("nan")), change("edge", "cost", 0),
            change("edge", "a", "missing"), change("edge", "b", "Fork"),
            change("edge", "id", "pipe"), change("edge", "passage", 1e-14),
            change("edge", "b", "Riffle"), change("root", "reaches", {str(i): 1 for i in range(17)})
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for sample in invalid:
                with self.subTest(sample=sample):
                    path.write_text(sample)
                    with self.assertRaises(ValueError):
                        read_river(path)
            run = subprocess.run([sys.executable, "-B", str(HERE / "plan.py"), str(path)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("输入错误", run.stderr)
            self.assertEqual(run.stdout, "")

    def test_decimal_is_exact(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            data = json.loads((HERE / "examples/fork.json").read_text())
            data["barriers"][0]["passage"] = 0.1
            path.write_text(json.dumps(data))
            river, _ = read_river(path)
            self.assertEqual(next(e.passage for e in river.edges if e.name == "weir"), Fraction(1, 10))


if __name__ == "__main__":
    unittest.main()
