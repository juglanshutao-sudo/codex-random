import itertools
import math
import unittest

from model import Sequence, draw_parents, exact_filter, filter_series, metrics, simulate
from study import compare


class BayesTests(unittest.TestCase):
    def test_oracle_by_path_enumeration(self):
        seq = Sequence((1, 0, 1, 0, 0), (.92, .6, .75, .99, .51), .17, .32)
        for end, value in enumerate(exact_filter(seq), 1):
            mass = [0.0, 0.0]
            for path in itertools.product((0, 1), repeat=end):
                p = seq.prior if path[0] else 1 - seq.prior
                for t, state in enumerate(path):
                    if t:
                        p *= seq.flip if state != path[t-1] else 1 - seq.flip
                    q = seq.reliability[t]
                    p *= q if state == seq.observations[t] else 1 - q
                mass[path[-1]] += p
            self.assertAlmostEqual(value, mass[1] / sum(mass))

    def test_reversal_after_apparent_certainty(self):
        s = Sequence((1,) * 500 + (0,) * 500, (.98,) * 1000, 0.0)
        self.assertAlmostEqual(list(exact_filter(s))[-1], .5, places=9)

    def test_deterministic_endpoints(self):
        s = Sequence((1, 0, 0), (.4,) * 3, 1.0, 0.0)
        self.assertEqual(list(exact_filter(s)), [0, 1, 0])

    def test_invalid_input(self):
        for obj in [{}, {"observations": [True], "reliability": .9},
                    {"observations": [0], "reliability": []},
                    {"observations": [0], "reliability": math.nan},
                    {"observations": [0], "reliability": 1},
                    {"observations": [1], "reliability": .7, "reliabilty": .7}]:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                Sequence.from_json(obj)


class ParticleTests(unittest.TestCase):
    def test_alignment_and_founders(self):
        seq = simulate(42, "pulsed", 42)
        baseline = filter_series(seq, 18, 72, None)
        adaptive = filter_series(seq, 18, 72, .5)
        self.assertEqual(baseline[0]["estimate"], adaptive[0]["estimate"])
        for trace in (baseline, adaptive):
            self.assertEqual(trace, filter_series(seq, 18, 72, None if trace is baseline else .5))
            for a, b in zip(trace, trace[1:]):
                self.assertLessEqual(b["founders"], a["founders"])
                if not b["resampled"]:
                    self.assertEqual(b["founders"], a["founders"])
        self.assertEqual(metrics(baseline)["resamples"], 42)

    def test_equal_ess_and_one_particle(self):
        s = Sequence((0,) * 13, (.5,) * 13)
        for n in (1, 19):
            trace = filter_series(s, 2, n, 1)
            self.assertEqual(metrics(trace)["resamples"], 0)
            self.assertTrue(all(r["ess_before"] == n and r["founders"] == n for r in trace))

    def test_weights_accumulate_without_resampling(self):
        # With static states, infer prior particle odds from the first weighted
        # estimate. Independent likelihood multiplication predicts the second.
        s = Sequence((1, 1), (.8, .8), 0)
        first, second = filter_series(s, 97, 24, 0)
        p = first["estimate"]
        self.assertAlmostEqual(second["estimate"], 4 * p / (1 + 3 * p))

    def test_parent_zero_mass_and_bin_edges(self):
        self.assertEqual(draw_parents([0, .25, .75], [0, .249, .25, .999]), [1, 1, 2, 2])

    def test_paired_intervals_keep_correlated_observations(self):
        rows = []
        for x in (1, 3, 5):
            rows.append(dict(always_rmse=x, adaptive_rmse=x, always_founders=x,
                             adaptive_founders=x+2, always_resamples=x, adaptive_resamples=x-1))
        result = compare(rows, "demo", 19, .01)
        self.assertEqual(result["founders"]["ci95"], [2, 2])
        self.assertTrue(result["meets_joint_criterion"])


if __name__ == "__main__":
    unittest.main()
