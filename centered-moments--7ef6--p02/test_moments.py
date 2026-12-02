import math
import statistics
import unittest
from fractions import Fraction as Q

from moments import State, exact_variance, summarize, merge, estimates, measure


class MomentsTest(unittest.TestCase):
    def test_identity_and_between_groups(self):
        a, b = summarize([0., 0.]), summarize([4., 4.])
        self.assertEqual(merge(State(), a), a)
        self.assertEqual(merge(b, State()), b)
        self.assertEqual(merge(a, b), State(4, 2., 16.))

    def test_oracle(self):
        for xs in ([0.1, 0.2, 0.3], [1e12, math.nextafter(1e12, math.inf)], [2., 2.]):
            self.assertEqual(exact_variance(list(map(Q.from_float, xs))),
                             statistics.variance(list(map(Q.from_float, xs))))

    def test_tiny_constant(self):
        for xs, want in [([4., 6.], 2.), ([2.] * 5, 0.)]:
            result, _ = estimates(xs, 2)
            for value in result.values():
                self.assertEqual(value, want)
        self.assertIsNone(measure(0., Q(0))["relative"])

    def test_exact_error(self):
        self.assertGreater(float(measure(1., Q(1) + Q(1, 2**90))["absolute"]), 0.)

    def test_unrepresentable_error(self):
        err = measure(0., Q(1, 2**2150))
        self.assertEqual(err["relative"], 1.)
        self.assertEqual(Q(err["absolute_exact"]), Q(1, 2**2150))

    def test_intermediate_nodes(self):
        xs = [float(i) for i in range(18)]
        for chunk in (1, 4, 8, 18, 40):
            result, trace = estimates(xs, chunk, trace=True)
            leaves = trace["leaves"]
            for method in ("left", "balanced"):
                spans = {leaf["id"]: (leaf["start"], leaf["start"] + leaf["n"]) for leaf in leaves}
                for event in trace[method]:
                    left, right = spans.pop(event["left"]), spans.pop(event["right"])
                    self.assertEqual(left[1], right[0])
                    self.assertEqual(event["n"], right[1] - left[0])
                    spans[event["id"]] = (left[0], right[1])
                self.assertEqual(list(spans.values()), [(0, len(xs))])
                self.assertAlmostEqual(result[method], statistics.variance(xs))

    def test_storage_delta(self):
        from moments import analyze
        x = Q(10**12)
        report = analyze([x, x + Q(1,10**6)])
        self.assertEqual(report["distinct_stored"], 1)
        self.assertEqual(Q(report["reference_exact"]), 0)
        self.assertEqual(Q(report["storage_variance_delta_exact"]), -Q(1,2*10**12))

    def test_extremes(self):
        from moments import analyze
        report = analyze([Q(10**200)] * 2)
        self.assertEqual(report["methods"]["raw"]["status"], "nonfinite arithmetic")
        self.assertEqual(report["methods"]["balanced"]["absolute_exact"], "0")
        for xs in ([], [0.], [1., math.inf]):
            with self.assertRaises(ValueError):
                estimates(xs, 1)
