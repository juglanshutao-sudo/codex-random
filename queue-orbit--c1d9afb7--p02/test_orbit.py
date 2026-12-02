import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import random
import unittest

from orbit import Job, POLICIES, digest, draw_trace, metrics, run, starvation_trace


class Dispatch(unittest.TestCase):
    def test_hand_timed_counterexample(self):
        for policy, expected in zip(POLICIES, [1, 65, 13]):
            starts = {s.job.id: s.start for s in run(starvation_trace(), policy, 12)}
            self.assertEqual(starts[1], expected)

    def test_dispatch_ties_and_no_preemption(self):
        jobs = [Job(9, 0, "H", 5), Job(2, 1, "L", 1), Job(4, 5, "H", 1)]
        self.assertEqual([x.job.id for x in run(jobs, "aging", 4)], [9, 2, 4])
        self.assertEqual([x.job.id for x in run(jobs, "aging", 4.5)], [9, 4, 2])
        jobs = [Job(99, 0, "L", 1), Job(3, 0, "H", 1)]
        self.assertEqual(run(jobs, "fifo")[0].job.id, 3)
        self.assertEqual(run(jobs, "strict")[0].job.id, 3)

    def test_oracle_for_ties_and_mixed_services(self):
        rng = random.Random(89)
        for _ in range(30):
            jobs = [Job(i, rng.randrange(25), rng.choice("HL"), rng.choice([.5, 1, 4]))
                    for i in range(32)]
            for policy in POLICIES:
                todo, oracle, clock = list(jobs), [], 0
                while todo:
                    clock = max(clock, min(j.arrival for j in todo))
                    def rank(j):
                        low = j.cls == "L" and (policy == "strict" or
                              (policy == "aging" and clock - j.arrival < 4))
                        return low, j.arrival, j.id
                    j = min((j for j in todo if j.arrival <= clock), key=rank)
                    oracle.append((j.id, clock))
                    clock += j.service
                    todo.remove(j)
                got = [(s.job.id, s.start) for s in run(jobs, policy, 4)]
                self.assertEqual(got, oracle)

    def test_replay_and_idle_control(self):
        a, seeds = draw_trace(6, "burst", 10)
        self.assertEqual((a, seeds), draw_trace(6, "burst", 10))
        self.assertNotEqual(a, draw_trace(6, "burst", 11)[0])
        self.assertNotEqual(seeds["L"], seeds["H"])
        idle = [Job(0, 5, "L", 1), Job(1, 8, "H", 1)]
        for policy in POLICIES:
            self.assertEqual([s.wait for s in run(idle, policy)], [0, 0])

    def test_witness_csv_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            script = Path(__file__).with_name("orbit.py")
            args = [sys.executable, "-B", str(script), "replay"]
            direct = subprocess.check_output(args + ["--witness", "--out", str(base/"a")])
            imported = subprocess.check_output(args + ["--input", str(base/"a"/"arrivals.csv"),
                                                        "--out", str(base/"b")])
            self.assertEqual(json.loads(direct), json.loads(imported))
        jobs = [Job(3, -0., "H", 1), Job(5, 1, "L", 2)]
        self.assertEqual(digest(jobs), digest([Job(5, 1., "L", 2.), Job(3, 0, "H", 1.)]))
        self.assertNotEqual(digest(jobs), digest([Job(3, 0, "H", 2), jobs[1]]))

    def test_validation_empty_and_measurement(self):
        for jobs in ([Job(1, 0, "H", 0)], [Job(1, -1, "H", 1)],
                     [Job(1, math.nan, "L", 1)], [Job(1, 0, "other", 1)],
                     [Job(1, 0, "H", 1), Job(1, 1, "L", 1)]):
            with self.assertRaises(ValueError):
                run(jobs, "fifo")
        self.assertEqual(run([], "fifo"), [])
        self.assertIsNone(metrics([])["p95"])
        self.assertEqual(metrics(list(range(1, 21)))["p95"], 19)
        self.assertEqual(metrics([39.9, 40])["long_fraction"], .5)


class HeldOut(unittest.TestCase):
    def test_matched_load_and_service_seed(self):
        from sensitivity import service_trace
        for n in (0, 1, 2, 3, 32, 33):
            jobs = [Job(i, i/2, "L" if i%3 else "H", 1.) for i in range(n)]
            mixed = service_trace(jobs, "mixed", 19, "burst", 0)
            self.assertEqual(sum(j.service for j in mixed), n)
            self.assertEqual(sum(j.service == 1. for j in mixed), n%2)
            self.assertEqual([(j.id, j.arrival, j.cls) for j in jobs],
                             [(j.id, j.arrival, j.cls) for j in mixed])
            self.assertEqual(mixed, service_trace(jobs, "mixed", 19, "burst", 0))
            self.assertEqual(run(mixed, "aging", 0), run(mixed, "fifo"))
        self.assertNotEqual(mixed, service_trace(jobs, "mixed", 20, "burst", 0))

    def test_both_directions_of_total_wait_difference(self):
        from sensitivity import witness_rows
        rows = witness_rows()
        for label, expected_delta in (("short-low", -9.75), ("short-high", 9.75)):
            total = {pol:sum(r["wait"] for r in rows if r["policy"] == pol and
                              r["scenario"] == label) for pol in POLICIES}
            self.assertAlmostEqual(total["fifo"]-total["strict"], expected_delta)
            self.assertEqual(total["strict"], total["aging"])


if __name__ == "__main__":
    unittest.main()
