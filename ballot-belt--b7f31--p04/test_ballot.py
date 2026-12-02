import csv
import gzip
import json
import subprocess
import sys
import unittest
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from belt import at, counts, distributions, minimum_design, plan, upper
from experiment import write_study

ROOT = Path(__file__).resolve().parent


class ExactChecks(unittest.TestCase):
    def test_all_subsets_and_direct_coverage(self):
        for N in range(1, 9):
            for n in range(1, N+1):
                samples = list(combinations(range(N), n))
                for D in range(N+1):
                    hist = Counter(sum(item < D for item in s) for s in samples)
                    exact, approx = distributions(N, n, D)
                    for x in range(n+1):
                        actual = Fraction(sum(k for v, k in hist.items() if v <= x), len(samples))
                        self.assertEqual(exact[x], actual, (N, n, D, x))
                    for beta in map(Fraction, ("1/10", "1/4", "1/2")):
                        ce, cb, rh, rb, pb = plan(N, n, D, beta)
                        for i, (c, risk) in enumerate(((ce, rh), (cb, rb))):
                            observed_cover = sum(k for x, k in hist.items() if upper(N, n, x, beta)[i] >= D)
                            self.assertEqual(Fraction(observed_cover, len(samples)), 1-risk)
                            table = (exact, approx)[i]
                            self.assertLessEqual(at(table, c), beta)
                            self.assertGreater(at(table, c+1), beta)
                        self.assertEqual(at(approx, cb), pb)

    def test_nist_reference_table(self):
        # N=100 sets p=0.01..0.12 on the same binomial grid as NIST (n=52,c=3).
        expected = (998, 980, 930, 845, 739, 620, 502, 394, 300, 223, 162, 115)
        for D, rounded in enumerate(expected, 1):
            self.assertLess(abs(distributions(100, 52, D)[1][3] - Fraction(rounded, 1000)), Fraction(1, 1000))

    def test_binomial_by_independent_bernoulli_updates(self):
        from itertools import accumulate
        for N in (4, 7, 12):
            for D in range(N+1):
                p = Fraction(D, N)
                mass = [Fraction(1)]
                for n in range(1, N+1):
                    mass = [a*(1-p) + b*p for a,b in zip(mass + [0], [0] + mass)]
                    self.assertEqual(tuple(accumulate(mass)), distributions(N, n, D)[1])

    def test_edges_and_unsafe_case(self):
        self.assertEqual(plan(10, 1, 9, "0.1")[:4], (0, 0, Fraction(1, 10), Fraction(1, 10)))
        self.assertEqual(upper(10, 10, 4, "1/10")[0], 4)
        self.assertEqual(upper(10, 4, 4, "1/10"), (10, 10))
        self.assertEqual(plan(48, 13, 47, "1/4")[:4], (11, 12, 0, Fraction(13, 48)))

    def test_cli_bad_input_and_recovery(self):
        for args in (["plan", "4", "5", "3"], ["belt", "9", "4", "5"],
                     ["risk", "0", "1", "0", "-1"], ["plan", "9", "1", "0", "--beta", "1/0"],
                     ["risk", "8", "4", "0", "5"]):
            run = subprocess.run([sys.executable, ROOT/"ballot.py", *args], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertNotIn(b"Traceback", run.stderr)
        run = subprocess.check_output([sys.executable, ROOT/"ballot.py", "belt", "24", "8", "0"])
        self.assertEqual(json.loads(run)["exact_upper_defects"], 5)

    def test_design_weights_and_minimality(self):
        for size in range(1, 10):
            for draw in range(1, size+1):
                for defects in range(size+1):
                    for k, model in enumerate(("exact", "binomial")):
                        weights, total = counts(size, draw, defects, model)
                        self.assertEqual(tuple(Fraction(w,total) for w in weights),
                                         distributions(size, draw, defects)[k])
            for good in range(size):
                for bad in range(good+1, size+1):
                    for alpha, beta in [(Fraction(1,4), Fraction(1,2)), (Fraction(1,20), Fraction(1,10))]:
                        result = minimum_design(size, good, bad, alpha, beta)
                        for i, model in enumerate(("exact", "binomial")):
                            feasible = []
                            for n in range(1, size+1):
                                for c in range(n+1):
                                    pr = 1 - distributions(size, n, good)[i][c]
                                    cr = distributions(size, n, bad)[i][c]
                                    if pr <= alpha and cr <= beta:
                                        feasible.append((n,c))
                            if not feasible:
                                self.assertIsNone(result[model])
                                continue
                            nmin = feasible[0][0]
                            cutoffs = [c for n,c in feasible if n==nmin]
                            self.assertEqual(result[model]["n"], nmin)
                            self.assertEqual(result[model]["feasible_cutoffs"], [min(cutoffs), max(cutoffs)])
                            self.assertEqual(result[model]["chosen_cutoff"], max(cutoffs))
                            self.assertEqual(Fraction(result[model]["actual_consumer_risk"]["fraction"]),
                                             distributions(size, nmin, bad)[0][max(cutoffs)])

    def test_design_cli_and_invalid_quality_points(self):
        run = subprocess.check_output([sys.executable, ROOT/"ballot.py", "design", "36", "1", "6"])
        report = json.loads(run)
        self.assertEqual(report["plans"]["exact"]["n"], 18)
        self.assertIsNone(report["plans"]["binomial"])
        for good,bad in ((2,2),(3,2),(-1,0)):
            with self.assertRaises(ValueError):
                minimum_design(5, good, bad, "0.1", "0.1")

    def test_full_study_byte_equivalence(self):
        with TemporaryDirectory() as tmp:
            summary = write_study(tmp)
            for name in ("paired.csv.gz", "summary.json", "violations.csv"):
                self.assertEqual((Path(tmp)/name).read_bytes(), (ROOT/"evidence"/name).read_bytes())
            with gzip.open(Path(tmp)/"paired.csv.gz", "rt") as data:
                records = list(csv.DictReader(data))
            self.assertEqual(len(records), summary["rows"])
            high_group = [r for r in records if 2*int(r["n"]) > int(r["N"]) and 0 < int(r["D"]) < int(r["N"])]
            same = sum(r["exact_cutoff"] != r["binomial_cutoff"]
                       and r["exact_risk"] == r["binomial_actual_risk"] for r in high_group)
            self.assertEqual(summary["groups"]["over_half"]["same_risk_different_cutoff"], same)
            for bucket in summary["groups"].values():
                self.assertEqual(bucket["different"], bucket["same_risk_different_cutoff"]
                                 + bucket["binomial_actual_higher"] + bucket["binomial_actual_lower"])
