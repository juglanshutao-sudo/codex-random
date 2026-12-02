import csv
from fractions import Fraction as F
from pathlib import Path
from subprocess import run
import sys
import tempfile
import unittest

from rental import Study, cost, hard_horizons

ROOT = Path(__file__).resolve().parent


def play(buy, horizon, threshold):
    total = 0
    for day in range(1, horizon + 1):
        if day == threshold:
            return total + buy
        total += 1
    return total


class ResearchTests(unittest.TestCase):
    def test_timing(self):
        for price in range(1, 9):
            for horizon in range(1, 21):
                for threshold in [None, *range(1, 12)]:
                    self.assertEqual(cost(price, horizon, threshold), play(price, horizon, threshold))

    def test_hand_worked_distribution_and_strict_tail(self):
        study = Study(4)
        self.assertEqual(study.weights, (27, 36, 48, 64))
        row = study.fixed(2)
        self.assertEqual(row["rand_ratio"], F(256, 175))
        self.assertEqual(row["prob_ratio_gt_2"], F(36, 175))
        self.assertEqual((row["oracle"], row["det_cost"]), (2, 2))
        self.assertEqual(study.fixed(4)["det_cost"], 7)

    def test_all_horizons_and_coupling(self):
        for price in range(1, 21):
            study = Study(price)
            q = F(price-1, price)
            bound = 1 / (1 - q**price)
            for horizon in [*range(1, 3*price+1), 10**8]:
                self.assertEqual(study.fixed(horizon)["rand_ratio"], bound)
            endpoints = [study.coupling(F(x)) for x in (0, 1)]
            self.assertEqual(endpoints[0]["ratio_of_means"], bound)
            self.assertEqual(endpoints[0]["mean_of_ratios"], bound)
            self.assertEqual(endpoints[0]["mean_oracle"], endpoints[1]["mean_oracle"])
            if price > 1:
                threshold = F(1,price) + q**(price+1)
                self.assertEqual(study.coupling(threshold)["ratio_of_means"], 2-F(1, price))
                self.assertGreater(endpoints[1]["mean_of_ratios"], endpoints[1]["ratio_of_means"])

    def test_deterministic_reactive_counterfactual(self):
        study = Study(16)
        self.assertEqual(study.reactive_deterministic(F(0)), study.coupling(F(0))["same_marginal_det_ratio"])
        self.assertEqual(study.reactive_deterministic(F(1)), F(31, 16))
        self.assertNotEqual(study.reactive_deterministic(F(1)), study.coupling(F(1))["same_marginal_det_ratio"])

    def test_reverse_rank_preserves_margins_and_matches_ticket_enumeration(self):
        for price in range(1, 6):
            study = Study(price)
            tickets = [day for day, count in enumerate(study.weights, 1) for _ in range(count)]
            from collections import Counter
            expected = Counter(zip(tickets, reversed(tickets)))
            self.assertEqual({(t,h):p*study.total for t,h,p in study.reverse_rank_pairs()}, expected)
        s = Study(2)
        pairs = list(s.reverse_rank_pairs())
        self.assertEqual(sum(cost(2,h,t)*p for t,h,p in pairs)/sum(h*p for t,h,p in pairs), F(6, 5))

    def test_minimax_against_all_pure_strategies(self):
        for price in range(1, 13):
            law = hard_horizons(price)
            self.assertEqual(sum(law.values()), 1)
            oracle = sum(min(h,price)*p for h,p in law.items())
            for t in [*range(1,3*price+1), None]:
                mean = sum(play(price,h,t)*p for h,p in law.items())
                self.assertGreaterEqual(mean/oracle, Study(price).bound)
                if t is None or t <= price:
                    self.assertEqual(mean/oracle, Study(price).bound)

    def test_export_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"output"
            cmd = [sys.executable, "-B", str(ROOT/"rental.py"), "experiment", "--prices", "1,4", "--out", str(dest)]
            self.assertEqual(run(cmd, capture_output=True).returncode, 0)
            with (dest/"fixed.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 10)
            self.assertEqual(rows[-1]["rand_ratio"], "256/175")
            self.assertNotEqual(run(cmd, capture_output=True).returncode, 0)
            bad = run([sys.executable,"-B",str(ROOT/"rental.py"),"inspect","--buy","0"], capture_output=True)
            self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
