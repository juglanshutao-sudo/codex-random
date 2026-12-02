from contextlib import redirect_stdout
import csv
from decimal import Decimal
import io
import itertools
import math
import unittest
from unittest.mock import patch

from counter import branch, dual, exposure, roots, single, transition
from study import HIGH, Case, summary, trial
from validate import controls
from eclipse import main


class CounterTests(unittest.TestCase):
    def test_transition_fixtures(self):
        times = [0., .75, 1., 2.]
        for model, expected in (("prolongable", [1, 0, 0, 1]), ("nonprolongable", [1, 0, 1, 1])):
            ready = -math.inf
            actual = []
            for t in times:
                accepted, ready = transition(t, ready, 1., model)
                actual.append(accepted)
            self.assertEqual(actual, expected)

    def test_small_sequences_against_explicit_intervals(self):
        for indexes in itertools.combinations(range(9), 5):
            times = [i/4 for i in indexes]
            for model in ("prolongable","nonprolongable"):
                blocks, observed = [], []
                ready = -math.inf
                for t in times:
                    oracle = all(t >= past + 1 for past in blocks)
                    if oracle or model == "prolongable":
                        blocks.append(t)
                    result, ready = transition(t, ready, 1, model)
                    observed.append(result == oracle)
                self.assertTrue(all(observed))

    def test_half_open_intervals(self):
        # History point -0.5, then exposure points 0.5, 1.5, 2.5.
        with patch("counter.random.Random") as random_type:
            random_type.return_value.expovariate.side_effect = [.5, .5, 1., 1.]
            self.assertEqual(exposure(1, 1, 2.5, 1.5, "prolongable", 10), (2, 1))

    def test_zero_dead_time_and_zero_source(self):
        for model in ("prolongable", "nonprolongable"):
            events = []
            full, prefix = exposure(3, 0, 8, 3., model, 128, lambda *row:events.append(row))
            points = [r for r in events if r[1] == "exposure"]
            self.assertEqual(full, len(points))
            self.assertEqual(prefix, sum(r[0] < 3. for r in points))
            self.assertTrue(all(r[2] == "counted" for r in points))
            self.assertEqual(exposure(0, 1, 8, 1, model, 2), (0,0))

    def test_history_trace_does_not_change_measurement(self):
        for model in ("prolongable","nonprolongable"):
            for seed in range(10):
                events = []
                args = (3, 1, 20, 8, model, seed)
                self.assertEqual(exposure(*args), exposure(*args, lambda *e: events.append(e)))
                self.assertLess(events[0][0], 0)
                self.assertEqual(events, sorted(events))

    def test_inverse_and_peak(self):
        for y in (1e-70, .002, .25, .5*math.exp(-.5), math.nextafter(math.exp(-1), 0)):
            low, high = roots(y)
            self.assertLess(low, 1)
            self.assertGreater(high, 1)
            for x in (low, high):
                self.assertAlmostEqual(x*math.exp(-x)/y, 1., places=10)
        self.assertEqual(roots(math.exp(-1)), (1.,))
        self.assertEqual(single(9, 10).status, "above_peak")
        self.assertEqual(single(0, 10).status, "zero_count")
        self.assertEqual(branch(HIGH), "high")

    def test_dual_statuses_and_units(self):
        self.assertEqual(dual(0, 10, 2, 15).status, "zero_open")
        self.assertEqual(dual(2, 10, 0, 15).status, "zero_filtered")
        self.assertEqual(dual(0, 10, 0, 15).status, "zero_both")
        self.assertEqual(dual(6, 10, 3, 10, a=.5).status, "nonpositive")
        self.assertAlmostEqual(dual(20, 100, 18, 40, a=.3).rate, math.log(.45/.06)/.7)
        self.assertAlmostEqual(single(4, 12, tau=0, a=.5).rate, 2/3)
        self.assertEqual(dual(4, 10, 5, 20, tau=0, a=.4).rate, .5)

    def test_exact_tie_and_neighbors(self):
        for open_count, t1, filtered, t2, a in ((3, 10, 9, 80, .375),
                                                (2, 6, 7, 60, .35), (1, 3, 7, 60, .35)):
            self.assertEqual(dual(open_count, t1, filtered, t2, a=a).status, "nonpositive")
            self.assertEqual(dual(open_count, t1, filtered-1, t2, a=a).status, "nonpositive")
            self.assertEqual(dual(open_count, t1, filtered+1, t2, a=a).status, "ok")
        # All three decimal transmissions round to the same binary64 value.
        low = Decimal("0.37499999999999999999")
        high = Decimal("0.37500000000000000001")
        self.assertEqual(float(low), float(high))
        positive = dual(3, 10, 9, 80, a=low)
        self.assertEqual(positive.status, "ok")
        self.assertAlmostEqual(positive.rate / (1e-20 / (.375*.625)), 1, places=14)
        self.assertEqual(dual(3, 10, 9, 80, a=high).status, "nonpositive")

    def test_trial_replay_and_metrics(self):
        case = Case("test", HIGH, duration=100)
        row = trial(case, 120)
        self.assertEqual(row, trial(case, 120))
        self.assertNotEqual(row["open_seed"], row["filter_seed"])
        for r in summary([row, trial(case, 121)]):
            self.assertEqual(r["correct"] + r["wrong"] + r["rejected"], r["n"])
        crest = summary([trial(Case("test", 1.), 0)])
        self.assertTrue(all(r["wrong"] is None for r in crest))

    def test_archived_failure_via_trace_cli(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main(["trace", "--rate", ".5", "--duration", "1000", "--trial-index", "382"])
        output.seek(0)
        counts = {"open":0, "filtered":0}
        for row in csv.DictReader(output):
            if row["event"] == "counted":
                counts[row["arm"]] += 1
        self.assertEqual(counts, {"open":170, "filtered":59})

    def test_stationary_analytic_controls(self):
        for r in controls():
            self.assertLess(abs(r["standardized_mean_difference"]), 4)
            if r["expected_variance"] is not None:
                self.assertLess(abs(r["variance"] / r["expected_variance"] - 1), .20)


if __name__ == "__main__":
    unittest.main()
