import unittest
import numpy as np
from shockband import PRIOR, DAYS, design, radius, metrics, estimate, quantile_rank

class TestCalibration(unittest.TestCase):
    def test_hand_window_both_sides_of_shift(self):
        x = np.arange(PRIOR+DAYS, dtype=float)[None, :]
        fixed = radius(x, 19, False)
        roll = radius(x, 19, True)
        self.assertTrue(np.all(fixed == 197))
        np.testing.assert_array_equal(roll[0], np.arange(197,197+DAYS))

    def test_future_invariance(self):
        x = np.random.default_rng(13).uniform(size=(3,PRIOR+DAYS))
        for future in [0,5,49,279]:
            changed = x.copy()
            changed[:, PRIOR+future:] *= 500
            for w in [19,49,199]:
                np.testing.assert_array_equal(radius(x,w,True)[:,:future+1],
                                              radius(changed,w,True)[:,:future+1])

    def test_ranks_score_and_standard_error(self):
        self.assertEqual([quantile_rank(w) for w in [19,49,199]], [17,44,179])
        with self.assertRaises(ValueError):
            quantile_rank(3)
        hit,width,score = metrics(np.array([0,1,3]),np.ones(3))
        np.testing.assert_array_equal(hit,[True,True,False])
        np.testing.assert_array_equal(width,[2,2,2])
        np.testing.assert_array_equal(score,[2,2,42])
        self.assertAlmostEqual(estimate([1,3])[1],1.)

    def test_calendar_and_shock(self):
        _, calendar, scale = design("weekly")
        self.assertTrue(np.array_equal(calendar,scale))
        self.assertEqual(list(calendar[PRIOR-2:PRIOR+7]), [3,3,1,1,1,1,1,3,3])
        self.assertEqual(list(design("pulse")[2][PRIOR-1:PRIOR+8]), [1,3,3,3,3,3,3,3,1])

if __name__ == "__main__":
    unittest.main()
