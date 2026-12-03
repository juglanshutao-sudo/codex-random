"""Compare noise-study scores with an independent time-domain reception path."""
import numpy as np
import unittest

from noise import score, unit_noise
from receiver import CHANNELS, HOLDOUT, Transmission, qpsk


class NoiseChecks(unittest.TestCase):
    def test_received_window_and_erasure_scores(self):
        for taps, n in ((HOLDOUT, 17), (CHANNELS["null"], 32)):
            cp, offset, snr, seed = 8, -5, 25, 91
            symbols = qpsk(n, seed)
            tx = Transmission(symbols, cp, taps)
            noise = unit_noise(n, cp, seed, 1)
            scores = score(tx, offset, snr, noise[None,:])
            # Form a physical noisy time stream first; DFT and equalization follow.
            start = n+2*cp+offset
            theta = np.exp(2j*np.pi*np.arange(n)*offset/n)
            alpha = 10**(-snr/10)
            noisy = tx.linear[start:start+n] + np.sqrt(alpha)*noise[start:start+n]
            received = np.fft.fft(noisy)/theta
            for name, stats in scores.items():
                reconstructed = []
                for k in range(n):
                    if not tx.active[k]:
                        reconstructed.append(0)
                    elif name == "zf":
                        reconstructed.append(received[k]/tx.h[k])
                    else:
                        # Equivalent MAP-regularized scalar normal equation.
                        reconstructed.append(np.conj(tx.h[k])*received[k]/(abs(tx.h[k])**2+alpha))
                errors = abs(np.array(reconstructed)-symbols[1])**2
                np.testing.assert_allclose(stats["active_mse"][0], errors[tx.active].mean(),
                                           rtol=1e-12, atol=1e-14)
                np.testing.assert_allclose(stats["all_bin_mse"][0], errors.mean(),
                                           rtol=1e-12, atol=1e-14)

    def test_flat_known_variance_and_bias(self):
        n, cp, seed = 17, 8, 7
        tx = Transmission(qpsk(n,seed), cp, CHANNELS["flat"])
        samples = unit_noise(n,cp,seed,3)[None,:]
        for db in (10,25,40):
            alpha = 10**(-db/10)
            scores = score(tx,-3,db,samples)
            self.assertAlmostEqual(scores["zf"]["expected_mse"], alpha)
            reg = scores["regularized"]
            self.assertAlmostEqual(reg["expected_mse"],alpha/(1+alpha))
            self.assertAlmostEqual(reg["bias_mse"],(alpha/(1+alpha))**2)
            self.assertAlmostEqual(reg["expected_noise_mse"],alpha/(1+alpha)**2)

    def test_extreme_tap_variance(self):
        # On a flat channel the ZF error is pure noise; Var(MSE) = (N0/|h|²)²/N.
        from decimal import Decimal
        from noise import scalar_row
        for gain in (1e-77, 1e-78, 1e-80, 1e-100):
            tx = Transmission(qpsk(32,7), 8, ((0, gain),))
            stats = score(tx, 0, 25, unit_noise(32,8,7,0)[None,:])
            row = scalar_row(stats["zf"], 0)
            variance = float((Decimal(10)**Decimal("-2.5") / Decimal(str(gain))**2)**2 / 32)
            if np.isfinite(variance):
                self.assertAlmostEqual(row["conditional_variance"] / variance, 1)
            else:
                self.assertIsNone(row["conditional_variance"])
            self.assertTrue(np.isfinite(row["active_mse"]))
            self.assertTrue(np.isfinite(stats["regularized"]["conditional_variance"]))

    def test_noise_input_validation_and_replay(self):
        tx = Transmission(qpsk(32,77),8,CHANNELS["deep"])
        a = unit_noise(32,8,77,3)
        b = unit_noise(32,8,77,3)
        np.testing.assert_array_equal(a,b)
        self.assertFalse(np.array_equal(a,unit_noise(32,8,77,4)))
        with self.assertRaises(ValueError):
            unit_noise(32,8,77,-1)
        for bad in (float("nan"), float("inf"), -41, 161):
            with self.assertRaises(ValueError):
                score(tx,-4,bad,a[None,:])


if __name__=="__main__":
    unittest.main(verbosity=2)
