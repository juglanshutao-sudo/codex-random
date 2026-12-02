import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from random import Random

from queue_glass import Job, schedule, metrics


class DispatcherTests(unittest.TestCase):
    def test_rank_reversal(self):
        jobs = [Job("a", 0, 1, 8), Job("b", 0, 1, 9), Job("c", 0, 9, 1)]
        self.assertEqual(metrics(schedule(jobs, "fcfs"))["mean_flow"], 14 / 3)
        self.assertEqual(metrics(schedule(jobs, "predicted"))["mean_flow"], 10)

    def test_nonpreemption_arrivals_at_finish_and_idle_gap(self):
        jobs = [Job("a", 0, 5, 5), Job("b", 1, 4, 4), Job("c", 5, 1, 1), Job("d", 20, 2, 2)]
        self.assertEqual([(e.job.id, e.start) for e in schedule(jobs, "oracle")],
                         [("a", 0), ("c", 5), ("b", 6), ("d", 20)])

    def test_tied_arrivals_and_keys(self):
        jobs = [Job("b", 0, 1, 1), Job("a", 0, 1, 1)]
        for policy in ("fcfs", "oracle", "predicted"):
            self.assertEqual([e.job.id for e in schedule(jobs, policy)], ["a", "b"])

    def test_long_job_is_eventually_drained(self):
        jobs = [Job("long", 0, 9, 9)] + [Job(f"s{i}", i, 1, 1) for i in range(64)]
        oracle = schedule(jobs, "oracle")
        self.assertEqual((oracle[-1].job.id, oracle[-1].start), ("long", 64))
        self.assertEqual(metrics(oracle)["long_wait_share"], 1)
        self.assertEqual(metrics(schedule(jobs, "fcfs"))["long_wait_share"], 0)

    def test_slow_selector_reference(self):
        rng = Random(712)
        for _ in range(60):
            jobs = [Job(str(i), rng.randrange(20), rng.randrange(1, 8), rng.randrange(1, 5)) for i in range(35)]
            for policy in ("fcfs", "oracle", "predicted"):
                remaining, clock, expected = jobs[:], 0, []
                while remaining:
                    clock = max(clock, min(j.arrival for j in remaining))
                    ready = [j for j in remaining if j.arrival <= clock]
                    rank = {"fcfs": "arrival", "oracle": "size", "predicted": "estimate"}[policy]
                    first = min(ready, key=lambda j: (getattr(j, rank), j.arrival, j.id))
                    expected.append((first.id, clock))
                    clock += first.size
                    remaining.remove(first)
                self.assertEqual([(e.job.id, e.start) for e in schedule(jobs, policy)], expected)

    def test_event_output_cannot_alias_input_inode(self):
        with tempfile.TemporaryDirectory() as directory:
            trace = Path(directory) / "input.csv"
            output = Path(directory) / "results.csv"
            content = "id,arrival,size,estimate\na,0,2,2\n"
            trace.write_text(content)
            os.link(trace, output)
            proc = subprocess.run([sys.executable, str(Path(__file__).with_name("queue_glass.py")),
                                   "replay", str(trace), "--events", str(output)], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(trace.read_text(), content)

    def test_invalid_inputs(self):
        for job in [Job("", 0, 1, 1), Job("x", -1, 1, 1), Job("x", 0, 0, 1),
                    Job("x", 0, 1, math.nan), Job("x", 1e20, 1, 1)]:
            with self.assertRaises(ValueError):
                schedule([job], "fcfs")
        jobs = [Job("x", 0, 1, 1)] * 2
        with self.assertRaises(ValueError):
            schedule(jobs, "fcfs")


if __name__ == "__main__":
    unittest.main()
