import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from ledger import Case, Grid, experiment, midpoint, node, sample_grid

ENTRY = Path(__file__).resolve().with_name("ledger.py")


class QuadratureTests(unittest.TestCase):
    def test_rounded_coordinates_and_preserved_distance(self):
        x,d,w = node(5)
        self.assertEqual(x, 1.0)
        self.assertGreater(d, 0)
        self.assertEqual(node(-5), (d, d, w))

    def test_all_closed_forms_and_mirrors(self):
        for family, truth in (("constant", 1), ("polynomial", 1/6), ("left-log", 1),
                              ("right-log", 1), ("right-power", 4), ("left-power", 4)):
            with self.subTest(family=family):
                case = Case(family, alpha=0.75)
                result, _ = sample_grid(case, Grid(), "distance", {})
                self.assertEqual(case.reference(), truth)
                self.assertAlmostEqual(result[-1]["estimate"], truth, places=13)
        for kind in ("power", "log"):
            a = experiment(Case("left-"+kind), Grid())["rows"][-1]["estimate"]
            b = experiment(Case("right-"+kind), Grid())["rows"][-1]["estimate"]
            self.assertEqual(a, b)

    def test_truncation_mass_explains_plateau(self):
        case, grid = Case(alpha=0.99), Grid(cutoff=3, levels=9)
        row = sample_grid(case, grid, "distance", {})[0][-1]
        self.assertGreater(row["tail_mass"], 65)
        self.assertLess(abs(row["abs_error"]-row["tail_mass"]), 1e-4)

    def test_registered_hypothesis(self):
        res = experiment(Case(), Grid(initial=256, levels=1))
        naive, aware = res["rows"]
        self.assertGreater(naive["abs_error"]/max(math.ulp(2.0), aware["abs_error"]), 100)
        self.assertEqual(naive["skipped"], 94)
        self.assertEqual(aware["rounded"], 94)
        self.assertEqual(aware["skipped"], 0)

    def test_invisible_peak_first_reported_stop_is_false(self):
        case = Case("peak")
        result = experiment(case, Grid(tol=1e-8))
        for name, status in result["status"].items():
            self.assertTrue(status["false_at_first_stop"])
            hit = next(r for r in result["rows"] if r["method"]==name and r["delta_stop"])
            self.assertLess(hit["delta"], 1e-8)
            self.assertGreater(hit["abs_error"], 3)

    def test_equal_call_baseline(self):
        self.assertEqual(midpoint(Case("polynomial"), 2), 0.1875)
        for r in experiment(Case("polynomial"), Grid(levels=2))["rows"]:
            self.assertEqual(r["midpoint"], midpoint(Case("polynomial"),r["calls"]))

    def test_nested_counts_and_budget(self):
        # Pre-populate midpoint cache to count only direct DE calls.
        class Counter:
            def __init__(self):
                self.calls = 0

            def value(self, x, **kw):
                self.calls += 1
                return x*x

            def reference(self):
                return 1/3

            def tail_mass(self, d):
                return d-d*d+2*d**3/3

        for name in ("rounded", "distance"):
            case = Counter()
            rows, ended = sample_grid(case, Grid(levels=12, budget=160),name,
                                      dict.fromkeys(range(161), 0.0))
            self.assertEqual(ended, "budget")
            self.assertLessEqual(case.calls, 160)
            self.assertEqual(case.calls, sum(r["new_calls"] for r in rows))
            self.assertEqual(case.calls, rows[-1]["calls"])
            for r in rows:
                self.assertEqual(r["nodes"]-r["skipped"], r["calls"])
                direct = sample_grid(Case("polynomial"),
                    Grid(initial=r["half_intervals"], levels=1),name,{})[0][0]
                nested = experiment(Case("polynomial"),Grid(levels=r["level"]+1))["rows"]
                self.assertEqual(direct["estimate"], next(s["estimate"] for s in nested
                                 if s["method"]==name and s["level"]==r["level"]))

    def test_extreme_supported_parameters(self):
        for side in ("left-power","right-power"):
            case = Case(side, alpha=math.nextafter(1, 0))
            res = experiment(case, Grid(cutoff=6, levels=1))
            self.assertTrue(all(math.isfinite(r["estimate"]) for r in res["rows"]))

    def test_cli_formats_and_empty_budget(self):
        def cli(*options):
            return subprocess.run([sys.executable,"-B",str(ENTRY),*options],
                                  text=True, capture_output=True)
        empty = json.loads(cli("--budget","1","--format","json").stdout)
        self.assertEqual(empty["rows"], [])
        self.assertEqual(empty["status"]["distance"]["ended"], "budget")
        rows = list(csv.DictReader(io.StringIO(cli("--levels","1","--format","csv").stdout)))
        self.assertEqual(len(rows), 2)
        for options in (("--alpha","1"), ("--cutoff","inf"), ("--width","0"),
                        ("--tol","nan"), ("--initial","0"), ("--budget","-1"),
                        ("--center","1"), ("--levels","19")):
            self.assertEqual(cli(*options).returncode, 2)


if __name__ == "__main__":
    unittest.main()
