import contextlib
import csv
import gzip
import io
import json
import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import ledger
from model import CELLS, FIXTURES, feasible_interval, fit


class LedgerTests(unittest.TestCase):
    def test_null_and_mass_on_feasible_edges(self):
        for f in FIXTURES:
            self.assertEqual(f.low_probabilities(0), f.base)
            lo, hi = feasible_interval()
            for r in (lo+1e-8, hi-1e-8, -.16, .16):
                probs = f.low_probabilities(r)
                self.assertAlmostEqual(sum(probs), sum(f.base), places=14)
                self.assertAlmostEqual(probs[0]+probs[1], sum(f.base[:2]), places=14)
                self.assertAlmostEqual(probs[0]+probs[2], f.base[0]+f.base[2], places=14)
        with self.assertRaises(ValueError):
            FIXTURES[-1].low_probabilities(1.0)

    def test_analytic_diagonal_against_direct_pmf(self):
        for f in FIXTURES:
            for r in (-.16, 0, .16):
                table = f.low_probabilities(r)
                tail = sum(math.exp(-f.home-f.away)*(f.home*f.away)**k/math.factorial(k)**2
                           for k in range(2, 40))
                self.assertAlmostEqual(f.draw_probability(r), table[0]+table[3]+tail, places=14)

    def test_fit_recovers_population_truth(self):
        for true in (-.16, 0, .16):
            counts = [f.low_probabilities(true) for f in FIXTURES]
            self.assertAlmostEqual(fit(counts), true, places=12)

    def test_fit_empty_and_one_sided(self):
        blank = [[0]*4 for _ in FIXTURES]
        self.assertEqual(fit(blank), 0)
        for h, a in CELLS:
            counts = [row.copy() for row in blank]
            counts[0][2*h+a] = 18
            r = fit(counts)
            lo, hi = feasible_interval()
            self.assertLess(lo, r)
            self.assertLess(r, hi)
            self.assertGreater(r*FIXTURES[0].coefficients[2*h+a], 0)

    def test_two_phases_and_replay(self):
        train = list(ledger.stream("stable", 2, "train"))
        test = list(ledger.stream("stable", 2, "test"))
        self.assertEqual(train[-1][0]+1, test[0][0])
        self.assertEqual(len(set(r[0] for r in train+test)), 3600)
        counts = Counter((f, h, a) for _, f, h, a in test)
        row, _, _, by_fixture = ledger.trial("stable", 2)
        self.assertEqual(counts, Counter({(i,h,a): n for i,c in enumerate(by_fixture)
                                          for (h,a),n in c.items()}))
        self.assertAlmostEqual(row["gain"], row["baseline_nll"]-row["fitted_nll"])

    def test_registered_run_export_and_refusal(self):
        report, rows, prefixes, counts = ledger.run()
        self.assertEqual(len(rows), 120)
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)/"output"
            ledger.export(target, report, rows, prefixes, counts)
            self.assertEqual(json.loads((target/"summary.json").read_text()), report)
            with gzip.open(target/"counts.csv.gz", "rt") as handle:
                self.assertEqual(sum(int(row["matches"]) for row in csv.DictReader(handle)
                                     if row["phase"] == "test"), 144000)
            with self.assertRaises(ValueError):
                ledger.export(target, report, rows, prefixes, counts)

    def test_cli_rejects_invalid_replay(self):
        for bad in (["replay", "null", "40", "train"], ["replay", "null", "2", "test", "--count", "0"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                ledger.main(bad)


if __name__ == "__main__":
    unittest.main()
