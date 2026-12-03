import unittest

import numpy as np
from scipy import signal

import welch_lab as lab


class SpectralChecks(unittest.TestCase):
    def test_library_estimator_parity(self):
        x = np.random.default_rng(184).normal(size=(3, lab.N))
        for win in lab.WINDOWS:
            w = signal.get_window(win, lab.L)
            for overlap in lab.OVERLAPS:
                hop = int(lab.L*(1-overlap/100))
                f, result = signal.welch(x, fs=lab.FS, window=w, nperseg=lab.L,
                    noverlap=lab.L-hop, detrend=False, scaling="density", average="mean")
                np.testing.assert_equal(f[lab.BINS], lab.BINS)
                np.testing.assert_allclose(lab.estimate(x,w,hop,lab.BINS), result[:,lab.BINS], rtol=2e-14)

    def test_one_sided_energy_and_edges(self):
        w = np.ones(lab.L)
        bins = np.arange(lab.L//2 + 1)
        x = np.cos(np.pi*np.arange(lab.N))[None, :] + 2
        psd = lab.estimate(x, w, lab.L, bins)[0]
        self.assertAlmostEqual(psd[0], 4.)
        self.assertAlmostEqual(psd[-1], 1.)
        self.assertAlmostEqual(psd.sum()*lab.FS/lab.L, np.mean(x*x))

    def test_independent_gaussian_variance(self):
        w = np.ones(lab.L)
        for k, df in [(19,16), (0,8), (64,8)]:
            mean, variance = lab.gaussian_moments(w, lab.L, k, 0)
            self.assertAlmostEqual(mean,lab.true_density(k,0))
            self.assertAlmostEqual(2*mean**2/variance, df)
            self.assertEqual(lab.independent_and_overlap(w,lab.L,k), (df,df))

    def test_hann_half_overlap_and_endpoint(self):
        w = signal.get_window("hann",lab.L)
        dof = 30/(1+2*(14/15)*(1/6)**2)
        self.assertAlmostEqual(lab.independent_and_overlap(w,64,19)[1],dof)
        self.assertAlmostEqual(lab.independent_and_overlap(w,64,0)[1],dof/2)

    def test_colored_mean_from_lag_sum(self):
        w=signal.get_window("hann",lab.L)
        for k in lab.BINS:
            lags=np.arange(1,lab.L)
            covs=np.correlate(w,w,"full")[lab.L:]
            target=1 + 2*np.sum(.98**lags * covs * np.cos(2*np.pi*k*lags/lab.L))/(w@w)
            mean,_=lab.gaussian_moments(w,32,k,.98)
            self.assertAlmostEqual(mean, lab.sidedness(k)*target/lab.FS,places=12)

    def test_unit_variance_stationary_initial_condition(self):
        normals=np.array([[2.,0.,0.], [-3.,1.,0.]])
        expected=[2., 2*.98, 2*.98**2]
        np.testing.assert_allclose(lab.simulate(normals,.98)[0], expected)
        np.testing.assert_array_equal(normals[0],[2.,0.,0.])

    def test_interval_orientation_and_binomial_boundaries(self):
        lo,hi=lab.intervals(np.array([1.,2.]),12)
        self.assertTrue(np.all(lo < [1.,2.]) and np.all(hi > [1.,2.]))
        self.assertEqual(lab.wilson(0,2)[0],0)
        self.assertEqual(lab.wilson(2,2)[1],1)


if __name__ == "__main__":
    unittest.main()
