import csv
import io
import unittest

from dispatch import Job, POLICIES, simulate, workload
from probe import JOBS
from run import TRACE_HEADER


def run_trace(jobs, servers, delta, policy):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(TRACE_HEADER)
    measures = simulate(jobs, servers, delta, policy, trace=writer)
    output.seek(0)
    return measures, list(csv.DictReader(output))


class QueueTests(unittest.TestCase):
    def test_last_refresh_is_not_an_arrival(self):
        jobs = [Job(*x) for x in JOBS]
        _, rows = run_trace(jobs, 2, 1, "global")
        self.assertEqual([int(r["server"]) for r in rows], [0, 0, 1, 1, 1, 0])
        self.assertEqual(rows[3]["visible"], "2 1")
        self.assertEqual(rows[3]["actual_before"], "0 0")

    def test_tied_time_departure_then_broadcast_then_arrival(self):
        jobs = [Job(0, 1, (0, 1)), Job(0, 3, (1, 0)), Job(1, 2, (1, 0)), Job(1, 1, (1, 0))]
        _, stale = run_trace(jobs, 2, 1, "global")
        _, fresh = run_trace(jobs, 2, 0, "global")
        self.assertEqual([stale[i]["visible"] for i in (2, 3)], ["0 1", "0 1"])
        self.assertEqual([fresh[i]["visible"] for i in (2, 3)], ["0 1", "1 1"])
        self.assertEqual([int(r["server"]) for r in stale], [0, 1, 0, 0])
        self.assertEqual([int(r["server"]) for r in fresh], [0, 1, 0, 1])

    def test_window_warmup_retains_backlog_and_percentile(self):
        jobs = [Job(0, 5, (0,)), Job(1, 1, (0,)), Job(2, 2, (0,))]
        self.assertEqual(simulate(jobs, 1, 0, "two", warmup=1),
                         {"n": 2, "mean_wait": 4, "p95_wait": 4})

    def test_no_choice_and_random_control(self):
        jobs = workload(88, 1, 0.85, 120)
        outcomes = [simulate(jobs, 1, d, p) for p in POLICIES for d in (0, 0.3, 4)]
        self.assertTrue(all(m == outcomes[0] for m in outcomes))
        jobs = workload(88, 5, 0.85, 120)
        self.assertEqual(simulate(jobs, 5, 0, "random"), simulate(jobs, 5, 8, "random"))

    def test_completed_timeline_reconstructs_choices_and_inputs(self):
        # Reconstruct the published and true occupancy from past intervals on every
        # server, independent of the production implementation's pruning and clock.
        jobs = workload(91, 4, 0.8, 150)
        for policy in POLICIES:
            for delta in (0, 0.25, 1.6):
                _, rows = run_trace(jobs, 4, delta, policy)
                past = []
                for job, r in zip(jobs, rows):
                    at = float(r["arrival"])
                    last = at if not delta else max(i * delta for i in range(int(at / delta) + 2) if i * delta <= at)
                    self.assertEqual(float(r["snapshot_time"]), last)
                    # At periodic broadcasts, earlier arrivals exactly at the broadcast
                    # time have not been dispatched when this snapshot was taken.
                    def occupancy(t, fresh):
                        return [sum((a <= t if fresh else a < t) and t < e and s == k
                                    for a, e, s in past) for k in range(4)]
                    seen = occupancy(last, not delta)
                    live = occupancy(at, True)
                    self.assertEqual(list(map(int, r["visible"].split())), seen)
                    self.assertEqual(list(map(int, r["actual_before"].split())), live)
                    candidates = job.order[:{"global": 4, "two": 2, "random": 1}[policy]]
                    dest = next(k for k in candidates if seen[k] == min(seen[j] for j in candidates))
                    self.assertEqual(int(r["server"]), dest)
                    free_at = max([at] + [e for _, e, s in past if s == dest])
                    self.assertEqual(float(r["start"]), free_at)
                    self.assertEqual(float(r["finish"]), free_at + job.service)
                    self.assertEqual(float(r["wait"]), free_at - at)
                    past.append((at, float(r["finish"]), dest))
                self.assertEqual(len(past), len(jobs))


if __name__ == "__main__":
    unittest.main()
