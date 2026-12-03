import unittest

from compare import age_effect, compare
from lab import phases
from queue_model import SCALE, generate, simulate


class Diagnostics(unittest.TestCase):
    def test_shorter_wait_and_age_buckets(self):
        jobs = generate(5, 0.70, 4, 32*SCALE, 99)
        p, warm = 4*SCALE, 8*SCALE
        routes, _, _ = simulate(jobs, 5, 'stale', p)
        last = [0]*5
        count = []
        for job, row in zip(jobs, routes):
            other = job.a if row.server == job.b else job.b
            counterfactual = max(0, last[other] - job.arrival)
            self.assertEqual(row.other_wait, counterfactual)
            last[row.server] = row.finish
            if job.arrival >= warm:
                count.append((job.arrival % p, row.wrong, row.wait, counterfactual))
        for i, bucket in enumerate(phases(jobs, routes, warm, p)):
            group = [r for r in count if i*p/4 <= r[0] < (i+1)*p/4]
            self.assertEqual(bucket['measured'], len(group))
            self.assertEqual(bucket['longer_queue'], sum(r[1] for r in group))
            self.assertEqual(bucket['longer_queue_shorter_wait'], sum(r[1] and r[2] < r[3] for r in group))
            self.assertEqual(bucket['excess_wait_sum']*SCALE, sum(max(0, r[2]-r[3]) for r in group))

    def test_no_refresh_uses_only_tie_bit(self):
        jobs = generate(5, .80, 3, 6*SCALE, 30)
        result, _, _ = simulate(jobs, 5, 'stale', 6*SCALE)
        self.assertTrue(jobs)
        for job, row in zip(jobs, result):
            self.assertEqual((row.snapshot, row.seen_a, row.seen_b), (0, 0, 0))
            self.assertEqual(row.server, (job.a, job.b)[job.tie])

    def test_difference_in_differences(self):
        rows = []
        for seed in [4, 5]:
            for batch, fresh, stale in [(1, 5, 8), (8, 8, 13)]:
                for policy, value in [('fresh', fresh), ('stale', stale)]:
                    rows.append(dict(seed=seed, batch=batch, policy=policy,
                                     mean_wait=value+seed, period='4'))
        fresh, interaction = compare(rows, 1, 8)
        self.assertEqual(fresh['mean'], 3)
        self.assertEqual((interaction['mean'], interaction['low95'], interaction['high95']), (2, 2, 2))
        with self.assertRaisesRegex(ValueError, 'unpaired'):
            compare(rows[:-1], 1, 8)

    def test_empty_age_buckets(self):
        rows = [dict(batch=1, period=4, quarter=q, seed=s, measured=n, longer_queue=n,
                     longer_queue_shorter_wait=0, excess_wait_sum=0)
                for q, s, n in [(1, 0, 2), (4, 0, 2), (1, 1, 0), (4, 1, 2)]]
        summary, paired = age_effect(rows)
        self.assertEqual([r['nonempty_seeds'] for r in summary], [1, 2])
        self.assertEqual(paired, [])
