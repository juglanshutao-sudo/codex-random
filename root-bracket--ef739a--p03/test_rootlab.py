import unittest
from fractions import Fraction

from rootlab import Q, compare, rational, upper_decimal


class ConditionTests(unittest.TestCase):
    def test_real_to_complex(self):
        row = compare([Q(3,4),Q(5,4)], [Q(1,8),Q(0)])
        self.assertEqual(row["status"], "complex_pair")
        self.assertEqual(row["intervals"], [])

    def test_exact_merger(self):
        row = compare([Q(3,4),Q(5,4)], [Q(1,16),Q(0)])
        self.assertEqual(row["intervals"], [{"lo":"1","hi":"1","multiplicity":2}])

    def test_motion_bounds_and_prediction(self):
        # P=(x−2)(x−4), Δp=−3. The perturbed roots are exactly 1 and 5.
        row = compare([Q(4),Q(2)], [Q(-3),Q(0)])
        self.assertEqual([p["predicted_shift"] for p in row["pairs"]], ["-3/2","3/2"])
        self.assertEqual([float(p["motion_midpoint"]) for p in row["pairs"]], [-1,1])
        self.assertTrue(all(p["beats_no_motion"] for p in row["pairs"]))

    def test_model_not_defined_at_multiple_root(self):
        row = compare([Q(1)]*3, [-Q(1,64),Q(0),Q(0)])
        self.assertEqual(row["status"], "multiple_start")
        self.assertEqual(row["intervals"], [{"lo":"5/4","hi":"5/4","multiplicity":1}])

    def test_stationary_root(self):
        row = compare([Q(0),Q(1)], [Q(0),Q(1,100)])
        self.assertIsNone(row["pairs"][0]["relative_error_upper"])

    def test_bounds_survive_serialization(self):
        for exact in (Q(1,3), Q(2,7), Q(3,10**90), Q(10**90,37), Q(0)):
            self.assertGreaterEqual(Q(upper_decimal(exact)), exact)

    def test_exchange_with_even_event(self):
        row = compare([Q(0),Q(1)], [Q(0),Q(2)])
        self.assertEqual(row["path"]["events"], [{"lo":"1/2","hi":"1/2","order":2}])
        self.assertEqual(row["comparison_scope"], "endpoint_order_only")
        self.assertEqual([r["real_roots"] for r in row["path"]["regions"]], [2,2])

    def test_complex_middle_with_real_endpoints(self):
        row = compare([Q(1),Q(2)], [Q(0),Q(6)])
        self.assertEqual(row["comparison_scope"], "endpoint_order_only")
        self.assertEqual(len(row["path"]["events"]), 2)
        self.assertEqual([r["real_roots"] for r in row["path"]["regions"]], [2,0,2])
        self.assertEqual(row["path"]["discriminant_ascending"], ["1","-36","36"])

    def test_persistent_and_endpoint_events(self):
        fixed = compare([Q(1),Q(1)], [Q(0),Q(0)])
        self.assertEqual(fixed["path"]["branch_identity"], "persistent_multiple")
        at_end = compare([Q(-1),Q(1)], [Q(1),Q(0)])
        self.assertEqual(at_end["path"]["events"], [{"lo":"1","hi":"1","order":1}])
        at_start = compare([Q(0),Q(0),Q(0)], [Q(-1),Q(0),Q(0)])
        self.assertEqual(at_start["path"]["events"], [{"lo":"0","hi":"0","order":2}])

    def test_nearby_events_have_a_strictly_interior_witness(self):
        e = Q(1, 2**100)
        row = compare([Q(0), e, Q(1)], [Q(0), -2*e, Q(2)])
        events = row["path"]["events"]
        self.assertEqual([v["order"] for v in events], [2, 2])
        self.assertLess(Q(events[0]["hi"]), Q(events[1]["lo"]))
        samples = [Q(region["sample_t"]) for region in row["path"]["regions"]]
        self.assertEqual(len(samples), 3)
        for lo, sample, hi in zip((0,(1-e)/2,Q(1,2)), samples, ((1-e)/2,Q(1,2),1)):
            self.assertLess(lo,sample)
            self.assertLess(sample,hi)

    def test_close_events_at_path_boundaries(self):
        e = Q(1, 2**120)
        for start in (e, 1-e):
            # (x-start)(x-1+t) crosses at t=1-start.
            row = compare([start, Q(1)], [-start, Q(1)])
            samples = [Q(reg["sample_t"]) for reg in row["path"]["regions"]]
            self.assertEqual(len(samples), 2)
            self.assertTrue(0 < samples[0] < 1-start < samples[1] < 1)

    def test_safe_continuation(self):
        row = compare([Q(-1),Q(1)], [-Q(3),Q(0)])
        self.assertEqual(row["path"]["events"], [])
        self.assertEqual(row["comparison_scope"], "continuous_simple_branches")
        self.assertEqual(row["nearest_start_spacing"], "2")

    def test_exact_input(self):
        self.assertEqual(rational("0.1"), Q(1,10))
        with self.assertRaises(ValueError):
            rational(0.1)


if __name__ == "__main__":
    unittest.main()
