import unittest
import mpmath as mp
import numpy as np
from afterimage import case, solve


class RefinementTests(unittest.TestCase):
    def setUp(self):
        self.context = mp.workdps(70)
        self.context.__enter__()

    def tearDown(self):
        self.context.__exit__(None, None, None)

    def test_exact_start(self):
        info, rows = solve(np.eye(3), np.array([1., -2., 3.]))
        self.assertEqual(info['status'], 'fixed_point')
        self.assertFalse(info['meets_target'])
        self.assertTrue(all(r['backward'] == 0 for r in rows))

    def test_zero_rhs(self):
        _, rows = solve(np.eye(2), np.zeros(2))
        self.assertTrue(all(r['relative_forward'] is None and r['absolute_forward'] == 0 for r in rows))

    def test_exact_singularity(self):
        info, rows = solve(np.ones((2, 2)), np.ones(2))
        self.assertIn('oracle', info['status'])
        self.assertFalse(rows)

    def test_precision_collapse(self):
        A = np.array([[1., 1.], [1., 1.+1e-9]])
        info, rows = solve(A, np.ones(2))
        self.assertEqual(info['status'], 'fp32_singular')
        self.assertEqual([r['method'] for r in rows], ['FP64'])

    def test_high_precision_trace(self):
        A, b = case(16, 1e4, 5)
        info, rows = solve(A, b)
        self.assertTrue(info['meets_target'])
        self.assertLess(rows[-1]['relative_forward'], 1e-10)
        self.assertGreater(rows[1]['backward'], 100 * rows[-1]['backward'])

    def test_malformed_system(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            solve(np.array([[np.nan]]), np.ones(1))


if __name__ == '__main__':
    unittest.main()
