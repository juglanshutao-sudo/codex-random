import unittest
from pathlib import Path
from queue_model import Job, SCALE, generate, load_jobs, simulate

HERE = Path(__file__).parent


class Core(unittest.TestCase):
    def test_three_arrivals_herd(self):
        jobs = load_jobs(HERE / 'examples/herd.csv', 2)
        stale, completed, busy = simulate(jobs, 2, 'stale', SCALE)
        self.assertEqual([r.server for r in stale], [0, 1, 1, 1])
        self.assertEqual([r.wait / SCALE for r in stale], [0, 0, 4, 8])
        self.assertEqual((stale[3].true_a, stale[3].true_b), (1, 2))
        self.assertEqual((stale[3].seen_a, stale[3].seen_b), (1, 0))
        self.assertTrue(stale[3].wrong)
        self.assertEqual(completed, [1, 3])
        self.assertEqual(busy, [9 * SCALE, 12 * SCALE])
        fresh, _, _ = simulate(jobs, 2, 'fresh')
        self.assertEqual([r.server for r in fresh], [0, 1, 0, 1])

    def test_release_publish_dispatch(self):
        jobs = [Job(0, 2, 0, 1, 0), Job(2, 4, 0, 1, 0), Job(2, 4, 0, 1, 0)]
        rows, _, _ = simulate(jobs, 2, 'stale', 2)
        self.assertEqual([(r.seen_a, r.true_a) for r in rows], [(0, 0), (0, 0), (0, 1)])

    def test_sparse(self):
        for policy in ('random', 'stale', 'fresh'):
            jobs = [Job(5*i, 1, 0, 1, 0) for i in range(7)]
            rows, _, _ = simulate(jobs, 2, policy, 10)
            self.assertEqual(sum(r.wait for r in rows), 0)

    def test_zero_period(self):
        jobs = generate(5, 0.8, 4, 30 * SCALE, 18)
        self.assertEqual(simulate(jobs, 5, 'stale', 0), simulate(jobs, 5, 'fresh'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
