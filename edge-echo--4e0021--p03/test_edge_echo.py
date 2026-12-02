import unittest
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy import signal

from edge_echo import Case, Experiment, HISTORIES, history, summarize, twin_rows


class EdgeTests(unittest.TestCase):
    def test_figure_refuses_empty_or_partial_twins(self):
        from draw_demo import draw
        header = "length,order,phase,cutoff,history,index,reference,observed,gust\n"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for data in ("", "32,4,0,.06,upper,0,1,1,1\n"):
                with gzip.open(root/"samples.csv.gz", "wt") as f:
                    f.write(header + data)
                with self.assertRaisesRegex(ValueError, "32"):
                    draw(root, root/"figure.png")
                self.assertFalse((root/"figure.png").exists())

    def test_figure_refuses_inconsistent_twin_observations(self):
        from draw_demo import draw
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with gzip.open(root/"samples.csv.gz", "wt") as f:
                f.write("length,order,phase,cutoff,history,index,reference,observed,gust\n")
                for kind in ("upper", "lower"):
                    for i in range(32):
                        observed = 123.456 if kind == "lower" and i == 31 else i
                        f.write(f"32,4,0,.06,{kind},{i},{i},{observed},{i}\n")
            with self.assertRaisesRegex(ValueError, "same observed"):
                draw(root, root/"figure.png")
            self.assertFalse((root/"figure.png").exists())

    def test_explicit_pad_length_and_unaffected_gustafsson(self):
        case = Case(32, .25, 4, .06)
        nominal = Experiment(case)
        expanded = Experiment(case, pad_length=31)
        b, a = signal.butter(case.order, case.cutoff)
        np.testing.assert_array_equal(expanded.estimates["odd"],
                                      signal.filtfilt(b, a, nominal.crop, padtype="odd", padlen=31))
        np.testing.assert_array_equal(expanded.estimates["gust"], nominal.estimates["gust"])
        with self.assertRaises(ValueError):
            Experiment(case, pad_length=32)

    def test_indistinguishable_histories(self):
        exp = Experiment(Case(35, 0.6, 4, 0.06))
        for kind in HISTORIES:
            seq = history(exp.case, kind, 77, exp.crop)
            np.testing.assert_array_equal(seq[77:112], exp.crop)
        mirror = history(exp.case, "mirror", 77, exp.crop)
        self.assertEqual(mirror[76], exp.crop[1])
        self.assertEqual(mirror[112], exp.crop[-2])
        upper = exp.reference("upper")[0]
        lower = exp.reference("lower")[0]
        rows = list(twin_rows(exp, upper, lower))
        self.assertGreater(max(rows[0][-1], rows[-1][-1]), 0.2)

    def test_margin_exhaustive_against_brute_force(self):
        for n in range(1, 9):
            for flags in range(1 << n):
                ref = np.zeros(n)
                estimate = np.array([0.01 + ((flags >> i) & 1) for i in range(n)])
                result = summarize(estimate, ref)
                m = next((i for i in range((n+1)//2)
                          if max(estimate[i:n-i]) <= 0.01), None)
                self.assertEqual(result["trim"], m)
                self.assertEqual(result["retained"], n-2*m if m is not None else 0)

    def test_linear_superposition_of_hidden_steps(self):
        exp = Experiment(Case(64, 0.25, 2, 0.15))
        refs = {h: exp.reference(h)[0] for h in ("upper","hold","lower")}
        np.testing.assert_allclose((refs["upper"]+refs["lower"])/2, refs["hold"], atol=1e-12)

    def test_harmonic_oracle_and_full_context(self):
        for n, order, c in [(32,4,0.06),(128,2,0.35),(33,4,0.03)]:
            exp = Experiment(Case(n, 0.25, order, c))
            ref, context_delta, oracle = exp.reference("harmonic")
            self.assertLess(context_delta, 1e-9)
            self.assertLess(oracle, 1e-9)
            b, a = signal.butter(order,c)
            t = np.arange(n)
            freqs = np.array([0.027,0.19])
            _, resp = signal.freqz(b, a, worN=2*np.pi*freqs)
            y = abs(resp[0])**2*np.sin(2*np.pi*(freqs[0]*t+0.25))
            y += 0.30*abs(resp[1])**2*np.cos(2*np.pi*(freqs[1]*t+0.125))
            np.testing.assert_allclose(ref,y,atol=1e-9)

    def test_gustafsson_reversal(self):
        exp = Experiment(Case(64, 0.6, 4, 0.15))
        b, a = signal.butter(4,0.15)
        reverse = signal.filtfilt(b,a,exp.crop[::-1],method="gust")[::-1]
        np.testing.assert_allclose(reverse, exp.estimates["gust"], atol=1e-11)

    def test_invalid_parameters(self):
        for params in [(16,0,4,0.1),(32,-0.5,2,0.2),(32,0,5,0.2),(32,0,4,float("nan"))]:
            with self.subTest(params=params), self.assertRaises(ValueError):
                Case(*params)


if __name__ == "__main__":
    unittest.main()
