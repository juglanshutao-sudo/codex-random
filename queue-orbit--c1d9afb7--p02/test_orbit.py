import math
import random
import unittest

from orbit import Job, POLICIES, draw_trace, metrics, run, starvation_trace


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


if __name__ == "__main__":
    unittest.main()
