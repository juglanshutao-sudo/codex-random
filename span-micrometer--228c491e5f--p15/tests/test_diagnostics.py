import unittest
from test_span import gear
from span_micrometer import inspect, plan


def reading(g, pos, k, delta=0, u=.001):
    return {"position": pos, "k": k, "span_mm": g.width(k) + delta, "bound_mm": u}


class Diagnostics(unittest.TestCase):
    def test_closed_radius_edge_with_tiny_first_span(self):
        g = gear()
        r = g.radius(g.width(1))
        exact = gear(active_radii_mm=[r, r + .01])
        self.assertEqual(exact.contact(exact.width(1)), "inside-active-flank")
        self.assertEqual(plan(exact)["usable_k_range"], [1, 1])

    def test_local_agreement_distinguishes_nonuniform_arc(self):
        g = gear()
        records = [reading(g, pos, k, delta) for pos, delta in [("A", 0), ("B", .03)] for k in [3, 4]]
        r = inspect(g, records)
        self.assertEqual(r["inverse"]["status"], "inconsistent")
        self.assertEqual(r["inverse"]["lower_bound_row"], 3)
        self.assertEqual(r["inverse"]["upper_bound_row"], 1)
        self.assertEqual([p["status"] for p in r["pitch_checks"]], ["compatible"] * 2)

    def test_slope_violation_witness_across_nonadjacent_k(self):
        g = gear()
        r = inspect(g, [reading(g, "A", 3), reading(g, "A", 5, .04)])
        p, = r["pitch_checks"]
        self.assertEqual(p["status"], "base-pitch-mismatch")
        self.assertAlmostEqual(p["interval_mm"][0], g.pitch + .019)
        self.assertAlmostEqual(p["interval_mm"][1], g.pitch + .021)

    def test_repeat_conflict_and_unmatched_positions(self):
        g = gear()
        r = inspect(g, [reading(g, "A", 3), reading(g, "A", 3, .02), reading(g, "A", 4),
                        reading(g, "B", 5)])
        p, = r["pitch_checks"]
        self.assertEqual(p["status"], "inconsistent-repeats")
        self.assertIsNone(p["interval_mm"])
        self.assertEqual(p["low_rows"], [1, 2])

    def test_thinning_bounds_widen_projection(self):
        g = gear(inverse_thinning_mm=[0, .2])
        r = inspect(g, [reading(g, "A", 4, u=.001)])
        lo, hi = r["inverse"]["x_interval"]
        self.assertAlmostEqual(hi - lo, (.002 + .2 * g.co) / g.gain)
        self.assertLess(lo, .12)
        self.assertGreater(hi, .38)


if __name__ == "__main__":
    unittest.main()
