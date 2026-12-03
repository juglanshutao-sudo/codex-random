import csv
from math import log
from pathlib import Path
from statistics import mean, stdev
import unittest

from dispatch import Job
from sensitivity import RoutingPairs, service_jobs, summarize

EVIDENCE = Path(__file__).resolve().parent / "evidence"


class ConcentrationTests(unittest.TestCase):
    def test_pair_boundaries_and_warmup(self):
        pairs = RoutingPairs(2)
        for i, (arrival, server) in enumerate([(0, 1), (1, 1), (2, 1), (3, 1),
                                               (4, 1), (4.1, 0), (4.9, 0), (8, 0)]):
            pairs.observe(i, arrival, server)
        self.assertEqual((pairs.same, pairs.eligible), (2, 3))

    def test_marginal_service_changes_only_service(self):
        base = [Job(i, svc, (2, 1, 0)) for i, svc in enumerate([.01, log(10), log(10)+.001])]
        for law, expected in (("constant", [1, 1, 1]), ("two_point", [.25, .25, 7.75])):
            changed = service_jobs(base, law)
            self.assertEqual([j.service for j in changed], expected)
            self.assertEqual([(j.at, j.order) for j in base], [(j.at, j.order) for j in changed])
        self.assertEqual(service_jobs(base, "exponential"), base)

    def test_exponential_arms_match_original_and_random_is_compatible(self):
        with (EVIDENCE / "replicates.csv").open(newline="") as f:
            base = {(r["seed"], r["period"], r["policy"]): r["mean_wait"]
                    for r in csv.DictReader(f) if float(r["rho"]) == .85}
        rates = []
        with (EVIDENCE / "sensitivity.csv").open(newline="") as f:
            for r in csv.DictReader(f):
                if r["law"] == "exponential":
                    self.assertEqual(r["mean_wait"], base[r["seed"], r["period"], r["policy"]])
                    if r["period"] == "4" and r["policy"] == "random":
                        rates.append(int(r["same_server_pairs"])/int(r["eligible_pairs"]))
        self.assertEqual(len(rates), 20)
        self.assertLess(abs(mean(rates) - .125), 2.09303 * stdev(rates) / (20**.5))
        self.assertEqual(summarize(EVIDENCE) + "\n", (EVIDENCE / "sensitivity.txt").read_text())
