import unittest

import numpy as np
from quietbridge import (FAMILIES, WINDOWS, LENGTH, Transform, decide, distance_model,
                         generator, heap_phase, metrics, packets, reconstructions, simulate_oracle)


class QuietBridgeTests(unittest.TestCase):
    def test_transform_boundary_impulses_and_roundtrip(self):
        rng = generator(3, 2)
        x = rng.normal(size=LENGTH)
        x[[0,-1]] += 10
        for window in WINDOWS:
            for w, h in [(64,32),(128,16),(256,64)]:
                tr = Transform(w, h, window)
                np.testing.assert_allclose(tr.synthesis(tr.analysis(x)), x, atol=1e-12)
                impulse = np.zeros(LENGTH)
                impulse[0] = 1
                self.assertEqual(np.max(abs(tr.analysis(impulse)[-1])), 0)

    def test_blindness_and_positive_controls(self):
        for w in WINDOWS:
            tr = Transform(128, 32, w)
            for family in FAMILIES:
                for gap, bridge, distinct in [(192,0,False),(32,0,True),(192,.001,True)]:
                    pkt = packets(family, gap, bridge, 11)
                    a,b = (abs(tr.analysis(x)) for x in (pkt.plus,pkt.minus))
                    d,tie,_ = distance_model(a,b,0)
                    self.assertEqual(tie, not distinct)
                    self.assertGreater(d,1e-5) if distinct else np.testing.assert_array_equal(a,b)

    def test_oracle_independent_full_observations(self):
        tr = Transform()
        p = packets("chirp",192,.01,5)
        a,b = (abs(tr.analysis(x)) for x in (p.plus,p.minus))
        d,_,_ = distance_model(a,b,0)
        sigma = d/2
        rng = generator(910, 38)
        errors = 0
        for sign in np.resize([-1,1], 2000):
            truth = a if sign>0 else b
            y = truth + rng.normal(0, sigma, a.shape)
            guess = decide(y,a,b,rng,False)
            nearest = 1 if np.linalg.norm(y-a)<np.linalg.norm(y-b) else -1
            self.assertEqual(nearest,guess)
            errors += guess != sign
        _,_,predicted,_ = simulate_oracle(a,b,sigma,2,rng)
        self.assertAlmostEqual(predicted,.15865525,places=7)
        self.assertLess(abs(errors/2000-predicted),.032)

    def test_global_and_burst_alignment(self):
        p = packets("tone",192,0,1)
        for x in (p.plus, -p.plus):
            m = metrics(x,p.plus,p.masks)
            self.assertEqual(m["correct"],1)
            self.assertEqual(m["global_error"],0)
        m = metrics(p.minus,p.plus,p.masks)
        self.assertEqual(m["correct"],0)
        self.assertEqual(m["burst_error"],0)
        self.assertGreater(m["global_error"],1)
        self.assertEqual(metrics(0*p.plus,p.plus,p.masks)["correct"],.5)

    def test_heap_phase_tone_transport(self):
        tr = Transform(128,16,"gaussian")
        k = 11
        wave = np.cos(2*np.pi*k*np.arange(LENGTH)/128 + 0.7)
        exact = tr.analysis(wave)
        unit = heap_phase(abs(exact),tr)
        # A bin-centered interior tone advances by 2πkh/N per frame.
        expected = np.exp(2j*np.pi*k*tr.hop/tr.size)
        ratios = unit[10:50,k] / unit[9:49,k]
        np.testing.assert_allclose(ratios,expected,atol=.03)
        self.assertTrue(np.all(unit[:,[0,-1]].imag==0))

    def test_relative_fit_and_matched_cost(self):
        class Counting(Transform):
            def __init__(self):
                super().__init__()
                self.a, self.b = 0,0
            def analysis(self,x):
                self.a += 1
                return super().analysis(x)
            def synthesis(self,x):
                self.b += 1
                return super().synthesis(x)
        p = packets("chirp",192,.01,9)
        for method in ("gl","fast","heap-fast"):
            tr = Counting()
            mag = abs(tr.analysis(p.plus))
            tr.a=0
            rows = list(reconstructions(mag,tr,method,3,(1,8)))
            self.assertEqual((tr.a,tr.b),(8,8))
            self.assertLess(np.linalg.norm(abs(rows[-1][2])-mag), np.linalg.norm(abs(rows[0][2])-mag))
            self.assertTrue(np.isfinite(rows[-1][1]).all())

    def test_validation(self):
        with self.assertRaises(ValueError):
            Transform(64,64)
        for gap,bridge,seed in [(-2,0,1),(4,np.nan,1),(3,.2,1),(450,.2,1),(0,0,-1)]:
            with self.assertRaises(ValueError):
                packets("tone",gap,bridge,seed)
        for sigma in [-1,np.nan,np.inf]:
            with self.assertRaises(ValueError):
                distance_model(np.ones(1),np.zeros(1),sigma)


if __name__ == "__main__":
    unittest.main(verbosity=2)
