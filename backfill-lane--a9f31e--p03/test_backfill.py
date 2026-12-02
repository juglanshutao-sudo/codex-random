import unittest
from pathlib import Path
from backfill import Job, generate, metrics, read_jobs, simulate
from stress import prefix_work


class ScheduleTests(unittest.TestCase):
    def test_counterexample(self):
        jobs = read_jobs(Path(__file__).parent / 'examples/reservation.csv')
        for p, expected, util in [('fifo', [0, 4, 6, 7], .36), ('easy', [0, 4, 19, 1], .45)]:
            runs, promises = simulate(jobs, 4, p)
            starts = {r.job.id: r.start for r in runs}
            self.assertEqual([starts[j.id] for j in jobs], expected)
            self.assertEqual(metrics(runs, promises, 4)['util'], util)

    def test_before_shadow_equality_and_surplus_consumption(self):
        jobs = [Job('X', 0, 4, 5, 5), Job('H', 1, 7, 2, 2), Job('early', 1, 1, 4, 4),
                Job('extra', 1, 1, 10, 10), Job('blocked', 1, 1, 10, 10)]
        runs, p = simulate(jobs, 8, 'easy')
        info = {r.job.id: (r.start, r.reason) for r in runs}
        self.assertEqual(info['early'], (1, 'before_shadow'))
        self.assertEqual(info['extra'], (1, 'extra_slots'))
        self.assertEqual(info['H'][0], 5)
        self.assertGreater(info['blocked'][0], 1)
        self.assertTrue(all(x['promised_start'] >= info[x['head']][0] for x in p))

    def test_runtime_hidden_and_ties(self):
        jobs = [Job('gate', 0, 2, 3, 7), Job('H', 1, 4, 1, 1), Job('C', 1, 2, 1, 7)]
        runs, p = simulate(jobs, 4, 'easy')
        self.assertEqual(p[0]['promised_start'], 7)
        self.assertEqual([(r.job.id, r.start) for r in runs], [('gate', 0), ('H', 3), ('C', 4)])

    def test_simultaneous_release_and_batch(self):
        jobs = [Job('z', 4, 1, 1, 1), Job('a', 4, 1, 1, 1), Job('wide', 4, 2, 1, 1)]
        runs, p = simulate(jobs, 2, 'easy')
        self.assertEqual([(r.job.id, r.start) for r in runs], [('z', 4), ('a', 4), ('wide', 5)])
        self.assertEqual(p[0]['promised_start'], 5)

    def test_capacity_and_promises(self):
        for seed in range(10):
            jobs = generate(seed, 120, .95, .6, 2)
            for policy in ('easy', 'fifo'):
                runs, p = simulate(jobs, 8, policy)
                self.assertEqual(len(runs), len({r.job.id for r in runs}))
                self.assertEqual(len(runs), len(jobs))
                self.assertEqual(metrics(runs, p, 8)['violations'], 0)
                for slot in range(8):
                    end = 0
                    for r in (r for r in runs if slot in r.slots):
                        self.assertGreaterEqual(r.start, max(end, r.job.arrival))
                        self.assertEqual(len(set(r.slots)), r.job.width)
                        end = r.end

    def test_common_horizon_and_follower(self):
        jobs = read_jobs(Path(__file__).parent / 'examples/follower.csv')
        for policy, expected_horizon, busy_at_four in [('fifo', 25, 8), ('easy', 38, 11)]:
            runs, p = simulate(jobs, 4, policy)
            self.assertEqual(max(r.end for r in runs), expected_horizon)
            self.assertEqual(prefix_work(runs, 4), busy_at_four)
            self.assertEqual(prefix_work(runs, expected_horizon), 90)
            self.assertEqual(metrics(runs, p, 4)['violations'], 0)

    def test_invalid_and_single_width(self):
        for bad in [Job('x', 0, 5, 1, 1), Job('x', 0, 1, 5, 2), Job('x', -1, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                simulate([bad], 4, 'easy')
        single = [Job('one', 10, 4, 3, 3)]
        runs, p = simulate(single, 4, 'easy')
        self.assertIsNone(metrics(runs, p, 4)['narrow_p95'])
        self.assertEqual(metrics(runs, p, 4)['util'], 1)


if __name__ == '__main__':
    unittest.main()
