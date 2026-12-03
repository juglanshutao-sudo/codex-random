import unittest

import numpy as np

from experiment import count_tails, design, rates, values_for
from v0 import differences, tail


class ExactTests(unittest.TestCase):
    def test_fixed_example_and_all_ties(self):
        c, p = design(8), design(16)
        y = np.stack([np.arange(16).reshape(8, 2), np.full((8, 2), 7)])
        obs, ct, pt = count_tails(y, [0, 69], c, p)
        np.testing.assert_equal(obs, [-8,0])
        np.testing.assert_equal(ct, [2,70])
        np.testing.assert_equal(pt, [2,12870])

    def test_singletons_all_seventy_draws(self):
        vals = [5,1,8,-3,10,11,-20,42]
        y = np.tile(np.array(vals).reshape(1, 8, 1), (70, 1, 1))
        obs, ct, pt = count_tails(y,np.arange(70),design(8),design(8))
        direct = list(differences(vals))
        np.testing.assert_array_equal(obs,[stat for _,stat in direct])
        np.testing.assert_array_equal(ct,[tail(vals,stat) for _,stat in direct])
        np.testing.assert_array_equal(pt,ct)

    def test_change_of_units_in_both_implementations(self):
        c, p = design(8), design(16)
        for base, expected in ((np.arange(16.), (2,2)),
                               (np.repeat(7.,16), (70,12870)),
                               (np.repeat([0.,0.,0.,1.],4), (30,990))):
            for scale in (1., 1e-16, 1e16):
                y = (scale * base).reshape(1,8,2)
                obs, ct, pt = count_tails(y, [0], c, p)
                means = y[0].mean(axis=1)
                direct_obs = next(differences(means))[1]
                self.assertEqual((ct[0],pt[0]), expected)
                self.assertEqual((tail(means,direct_obs),tail(y.ravel(),direct_obs)), expected)
                self.assertAlmostEqual(obs[0]/scale, direct_obs/scale)

    def test_cutoff_boundaries(self):
        c, p = np.array([2,4]), np.array([366,368])
        exact = rates(c,p,(2,70))
        self.assertEqual((exact['person']['count'],exact['cluster']['count']), (1,1))
        self.assertEqual(exact['paired_difference']['only_person'], 0)
        nominal = rates(c,np.array([642,644]),(1,20))
        self.assertEqual(nominal['person']['count'],1)

    def test_seed_and_fully_correlated_boundary(self):
        y, draw = values_for(1.,5,7)
        np.testing.assert_array_equal(y[:,:,0],y[:,:,1])
        new_y,new_draw = values_for(1.,8,7)
        np.testing.assert_array_equal(new_y[:5],y)
        np.testing.assert_array_equal(new_draw[:5],draw)
        _,ct,pt = count_tails(y,draw,design(8),design(16))
        self.assertTrue(np.all(ct % 2 == 0) and np.all(pt % 2 == 0))


if __name__ == "__main__":
    unittest.main()
