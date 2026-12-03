from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest

from loadmix import WITNESS, case_file
from model import Case, analyze, exact_experiment


class LoadMix(unittest.TestCase):
    def setUp(self):
        self.c = case_file(WITNESS)

    def test_certificate(self):
        a = analyze(self.c)
        self.assertEqual(a["odds_ratios"]["standardized"], F(583,414))
        self.assertEqual(a["odds_ratios"]["crude"], F(213,635))
        root = a["boundary"]["root"]
        self.assertEqual(root, F(351,560))
        for delta in [-F(1,1000), F(0), F(1,1000)]:
            ratio = analyze(replace(self.c, new_mix=root+delta))["odds_ratios"]["crude"]
            self.assertEqual((ratio>1,ratio<1), (delta>0,delta<0))

    def test_attenuation_and_decomposition(self):
        for a,b,theta,w in product([F(1,8),F(3,4)], [F(1,8),F(7,8)],
                                   [F(1,3),F(1),F(5)], [F(0),F(1,4),F(1)]):
            x = replace(self.c, light=a, heavy=b, odds_ratio=theta, target_mix=w)
            result = analyze(x)
            std = result["odds_ratios"]["standardized"]
            factors = result["crude_decomposition"]
            self.assertEqual(factors["conditional"] * factors["noncollapsibility"] * factors["composition"],
                             result["odds_ratios"]["crude"])
            if a == b or w in (0,1) or theta == 1:
                self.assertEqual(std,theta)
            else:
                self.assertLess(min(theta,1),std)
                self.assertLess(std,max(theta,1))

    def test_boundary_classes(self):
        c = self.c
        for x, expect in [(replace(c, light=c.heavy), "never_tied"),
                          (replace(c, light=c.heavy, odds_ratio=F(1)), "all_tied"),
                          (replace(c, odds_ratio=F(1), old_mix=F(1)), "endpoint"),
                          (replace(c, old_mix=F(0)), "outside")]:
            self.assertEqual(analyze(x)["boundary"]["region"], expect)
        x = replace(c, light=c.heavy, heavy=c.light)
        self.assertLess(analyze(x)["boundary"]["slope"],0)

    def test_sampling_by_enumerating_individual_outcomes(self):
        # Six Bernoulli events. Compute estimated risks directly from raw bit patterns.
        c = replace(self.c, old_mix=F(2,3), new_mix=F(1,3))
        ps = [F(1,10), F(4,5), F(4,5), F(2,11), F(2,11), F(8,9)]
        results = {m: dict.fromkeys(("lower","tie","higher"), F(0)) for m in ("crude","standardized")}
        for bits in product((0,1), repeat=6):
            a,b,d,e,f,g = bits
            probability = F(1)
            for bit,p in zip(bits,ps):
                probability *= p if bit else 1-p
            deltas = {"crude": e+f+g-a-b-d, "standardized": (e+f+2*g)-(2*a+b+d)}
            for m,v in deltas.items():
                results[m]["higher" if v>0 else "lower" if v<0 else "tie"] += probability
        self.assertEqual(exact_experiment(c,3)["probabilities"],results)

    def test_support(self):
        x = replace(self.c, old_mix=F(1), new_mix=F(1))
        self.assertIsNone(exact_experiment(x,4)["probabilities"]["standardized"])
        result = exact_experiment(replace(x, target_mix=F(1)),4)["probabilities"]
        self.assertEqual(result["crude"],result["standardized"])
        with self.assertRaises(ValueError):
            exact_experiment(self.c,3)
        with self.assertRaises(ValueError):
            Case.read({})


if __name__ == "__main__":
    unittest.main()
