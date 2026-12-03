import unittest
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path

from bounds import identify
from mirror import read_observations, summarize
from study import observe


class BoundsTest(unittest.TestCase):
    def test_observation_equivalence_and_interior_median(self):
        obs = read_observations(Path("examples/equivalent.csv"))
        result = identify(obs, horizon=8, requested_median=4)
        self.assertEqual((result["median_lower"], result["median_upper"]), (1, None))
        for label, expected in (("short",1), ("late",9), ("target",4)):
            pairs = [(r["T_"+label], r["C_"+label]) for r in result["witnesses"]]
            self.assertEqual(observe(pairs), obs)
            self.assertEqual(sorted(c for _, c in pairs)[1], expected)
            self.assertEqual(summarize(observe(pairs))["corrected_median"], 2)
        self.assertEqual(identify(obs, horizon=10**60)["late_witness_median"], 10**60+1)

    def test_finite_interval_complete_and_all_events(self):
        sample = [(1,"E"), (2,"C"), (5,"C"), (9,"C")]
        for target in (2,3,4,5):
            res = identify(sample, requested_median=target)
            self.assertEqual((res["median_lower"],res["median_upper"]),(2,5))
            self.assertEqual(sorted(r["C_target"] for r in res["witnesses"])[1],target)
        for invalid in (1,6):
            with self.assertRaises(ValueError):
                identify(sample, requested_median=invalid)
        for status, upper in (("C", 0), ("E", None)):
            res = identify([(0,status)],horizon=0)
            self.assertEqual((res["median_lower"],res["median_upper"]),(0,upper))
        with self.assertRaises(ValueError):
            identify(sample, horizon=-1)

    def test_brute_force_latent_completions(self):
        # Exhaust all allowed C on {0,...,4}. The large endpoint 4 represents
        # arbitrary postponement past the largest observed time (2).
        types = list(product(range(3), "EC"))
        for n in range(1,5):
            for obs in combinations_with_replacement(types,n):
                res = identify(obs,horizon=3)
                axis = [(x,) if status=="C" else range(x,5) for x,status in obs]
                worlds = list(product(*axis))
                medians = {sorted(latent)[(n-1)//2] for latent in worlds}
                self.assertEqual(medians, set(range(res["median_lower"],
                    (4 if res["median_upper"] is None else res["median_upper"]) + 1)))
                for row in res["survival"]:
                    tails = [Fraction(sum(c>row["time"] for c in world),n) for world in worlds]
                    self.assertEqual((row["G_min"], row["G_max"]), (min(tails), max(tails)))
