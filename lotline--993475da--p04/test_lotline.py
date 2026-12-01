import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from model import Basket, LAWS, POLICIES, erlang_wait, quantile, read_baskets, simulate, waits, workload
from study import finite_window, interval

ROOT = Path(__file__).resolve().parent


class SimulationChecks(unittest.TestCase):
    def test_six_customer_tail_can_reverse(self):
        result = subprocess.run([sys.executable, str(ROOT / "lotline.py"), "trace",
                                 "--servers", "2", "--input", str(ROOT / "examples/six_baskets.csv"),
                                 "--summary"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["customers"], 6)
        self.assertEqual(summary["p95_minutes"], {"pool": 5, "shortest": 4})
        self.assertEqual(summary["shortest_minus_pool_p95_minutes"], -1)

    def test_counterexample(self):
        jobs = read_baskets(ROOT / "examples/four_baskets.csv")
        self.assertEqual(waits(jobs, simulate(jobs, 2, "pool")), [0, 0, 1, 4])
        self.assertEqual(waits(jobs, simulate(jobs, 2, "shortest")), [0, 0, 6, 1])

    def test_departures_before_arrivals_and_fcfs(self):
        jobs = [Basket(0, 1, 0), Basket(0, 2, 0), Basket(1, .5, .9)]
        for policy in POLICIES:
            trace = simulate(jobs, 2, policy)
            self.assertEqual(trace[-1].server, 0)
            self.assertEqual(trace[-1].start, 1)

    def test_one_server_identical_and_no_overlap(self):
        for law in LAWS:
            jobs = workload(479, 2, 3, .80, law, 600)
            self.assertEqual(simulate(jobs, 1, "pool"), simulate(jobs, 1, "shortest"))
            for policy in POLICIES:
                last = [0., 0., 0.]
                for b, v in zip(jobs, simulate(jobs, 3, policy)):
                    self.assertGreaterEqual(v.start, max(last[v.server], b.arrival))
                    self.assertAlmostEqual(v.finish - v.start, b.work)
                    last[v.server] = v.finish

    def test_single_server_analytic(self):
        self.assertAlmostEqual(erlang_wait(1, .5), 1.)
        self.assertAlmostEqual(erlang_wait(2, .5), 1/3)

    def test_quantile_and_paired_interval(self):
        self.assertEqual(quantile(list(range(1, 101))), 95)
        self.assertEqual(interval([1.5] * 5, 12), (1.5, 1.5))

    def test_finite_window_no_starts(self):
        jobs = [Basket(0, 200, 0)] * 3 + [Basket(1, 1, 0)] * 60
        for policy in POLICIES:
            data = finite_window(jobs, simulate(jobs, 3, policy), 3, policy)
            self.assertEqual(data["starts_seen"], 0)
            self.assertIsNone(data["seen_p95"])
            self.assertGreater(data["warm_p95"], data["cold_p95"])

    def test_independent_streams(self):
        a = workload(73, 0, 3, .8, "mixed", 80)
        b = workload(73, 0, 3, .8, "exponential", 80)
        self.assertEqual([(v.arrival, v.tie) for v in a], [(v.arrival, v.tie) for v in b])
        self.assertNotEqual(a, workload(73, 1, 3, .8, "mixed", 80))

    def test_bad_inputs_fail_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for line in ["0,nan,.5", "-1,1,.5", "0,1,1", "0,1,,3", "0,1", "0,inf,0"]:
                path.write_text("arrival,work,tie\n" + line + "\n")
                with self.subTest(line=line), self.assertRaisesRegex(ValueError, "row 2"):
                    read_baskets(path)
            result = subprocess.run([sys.executable, str(ROOT/"lotline.py"), "study", "--out", tmp],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("new output directory", result.stderr)


if __name__ == "__main__":
    unittest.main()
