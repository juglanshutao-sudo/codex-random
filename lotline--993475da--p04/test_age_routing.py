import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from age_routing import estimated_wait, simulate_elapsed
from model import Basket, read_baskets, simulate, workload

ROOT = Path(__file__).resolve().parent


class ElapsedChecks(unittest.TestCase):
    def test_mixed_survival_boundary(self):
        self.assertAlmostEqual(estimated_wait("mixed", 0., .49, 3), 2.51)
        self.assertEqual(estimated_wait("mixed", 0., .5, 3), 7.)
        self.assertEqual(estimated_wait("mixed", .08, .58, 3), 7.)
        self.assertAlmostEqual(estimated_wait("mixed", 0., 5.4, 1), .1)
        self.assertEqual(estimated_wait("mixed", 0., 0., 0), 0.)

    def test_hidden_basket_sizes_do_not_change_early_decisions(self):
        # Only the future changes. The service time of both busy checkouts is
        # still below .5 at the third arrival, so neither size has been revealed.
        def route(first, second, arriving):
            jobs = [Basket(0, first, 0), Basket(.1, second, 0), Basket(.2, arriving, .25)]
            return simulate_elapsed(jobs, 2, "mixed")[-1].server
        self.assertEqual(route(.5, 5.5, .5), route(5.5, .5, 5.5))

    def test_age_changes_choice_at_equal_headcounts(self):
        jobs = read_baskets(ROOT / "examples/elapsed.csv")
        elapsed = simulate_elapsed(jobs, 2, "mixed")
        shortest = simulate(jobs, 2, "shortest")
        self.assertEqual((elapsed[-1].server, shortest[-1].server), (1, 0))
        self.assertAlmostEqual(elapsed[-1].start, .9)
        self.assertAlmostEqual(shortest[-1].start, 5.5)

    def test_path_controls_with_independent_seed(self):
        for count in (1, 2, 5):
            for law, baseline in (("constant", "pool"), ("exponential", "shortest")):
                jobs = workload(791483, 11, count, .93, law, 2200)
                actual = simulate_elapsed(jobs, count, law)
                expected = simulate(jobs, count, baseline)
                for a, b in zip(actual, expected, strict=True):
                    self.assertAlmostEqual(a.start, b.start, places=9)

    def test_trace_exposes_third_policy_only_when_requested(self):
        command = [sys.executable, str(ROOT / "lotline.py"), "trace", "--input",
                   str(ROOT / "examples/elapsed.csv"), "--servers", "2"]
        old = subprocess.check_output(command, text=True)
        new = subprocess.check_output(command + ["--elapsed"], text=True)
        self.assertNotIn("elapsed_wait", next(csv.DictReader(io.StringIO(old))))
        self.assertAlmostEqual(float(list(csv.DictReader(io.StringIO(new)))[-1]["elapsed_wait"]), .3)
        summary = json.loads(subprocess.check_output(command + ["--elapsed", "--summary"], text=True))
        self.assertAlmostEqual(summary["p95_minutes"]["elapsed"], .3)
        rejected = subprocess.run(command + ["--elapsed", "--law", "constant"], text=True, capture_output=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("expects work = 1", rejected.stderr)
