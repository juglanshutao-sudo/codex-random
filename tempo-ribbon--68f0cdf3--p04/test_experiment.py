import csv
import gzip
import json
import unittest
from pathlib import Path

from experiment import Case, LENGTH, METHODS, acquire, align, cases, measure


class ExperimentTests(unittest.TestCase):
    def test_all_maps_and_raw_inputs(self):
        path = Path(__file__).parent / "evidence/grid/sensors.csv.gz"
        seen = 0
        with gzip.open(path, "rt", newline="") as file:
            reader = iter(csv.DictReader(file))
            for case in cases():
                x, y, g = acquire(case)
                self.assertEqual((g[0],g[-1]), (0,LENGTH-1))
                self.assertTrue(all(a < b for a,b in zip(g,g[1:])))
                for j in range(LENGTH):
                    row = next(reader)
                    self.assertEqual((row["signal"],int(row["drift"]),float(row["noise"]),
                                      int(row["seed"]),int(row["direction"]),int(row["j"])),
                                     (case.signal,case.drift,case.noise,case.seed,case.direction,j))
                    self.assertEqual(tuple(float(row[k]) for k in ("reference","query","truth")),
                                     (x[j],y[j],g[j]))
                seen += 1
            self.assertIsNone(next(reader, None))
        self.assertEqual(seen,218)

    def test_nonidentifiable_flat_signal(self):
        x,y,g = acquire(Case("flat",18,0,0))
        u,v,h = acquire(Case("flat",18,0,1))
        self.assertEqual((x,y),(u,v))
        self.assertGreater(abs(g[LENGTH//2]-h[LENGTH//2]),35)
        for method in METHODS:
            result = align(x, y, method)
            self.assertEqual(result.squared_cost, 0)
            self.assertGreater(measure(result, g, method)["mae"],11)

    def test_per_query_geometric_bound_and_nested_optima(self):
        for signal in ("chirp","periodic"):
            for seed in (0,3):
                x,y,g = acquire(Case(signal,18,.4,seed))
                last_cost = float("inf")
                for method,radius in zip(METHODS,(0,4,8,16,95)):
                    result = align(x,y,method)
                    self.assertLessEqual(result.squared_cost,last_cost)
                    last_cost = result.squared_cost
                    for j,p in enumerate(result.reference_times(LENGTH)):
                        self.assertGreaterEqual(abs(p-g[j])+1e-12, max(0,abs(g[j]-j)-radius))

    def test_paired_decisions_oracle(self):
        grid = Path(__file__).parent / "evidence/grid"
        with (grid/"trials.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows),218*5)
        verdict = json.loads((grid/"decisions.json").read_text())
        def mean(method, drift, noise, field):
            selection = [float(r[field]) for r in rows if r["signal"]=="chirp" and
                         int(r["drift"])==drift and float(r["noise"])==noise and r["method"]==method]
            self.assertEqual(len(selection),12)
            return sum(selection)/len(selection)
        gain = 1 - mean("r8",6,.12,"mae")/mean("linear",6,.12,"mae")
        gap1 = mean("r8",6,.12,"mae")-mean("full",6,.12,"mae")
        gap2 = mean("r8",18,0,"mae")-mean("full",18,0,"mae")
        ratio = mean("r8",6,.12,"cells")/mean("full",6,.12,"cells")
        self.assertAlmostEqual(verdict["H1"]["fraction_mae_reduction_vs_linear"], gain)
        self.assertAlmostEqual(verdict["H1"]["mae_gap_vs_full"], gap1)
        self.assertAlmostEqual(verdict["H1"]["cell_fraction_vs_full"], ratio)
        self.assertAlmostEqual(verdict["H2"]["mae_gap_vs_full"], gap2)
        self.assertEqual(verdict["H1"]["supported"], gain>=.3 and gap1<=.5 and ratio<=.2)
        self.assertEqual(verdict["H2"]["supported"], gap2>=1)
