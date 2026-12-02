import unittest
from unittest.mock import patch
from test_span import gear
from span_micrometer import inspect, plan


class ContactEdges(unittest.TestCase):
    def test_independent_reviewer_closed_upper_radius(self):
        g = gear(teeth=60, module_mm=.5, profile_shift=0, nominal_thinning_mm=0,
                 active_radii_mm=[14.10728025197065, 14.244427121228973],
                 instrument_range_mm=None)
        p = plan(g)
        self.assertEqual(p["usable_k_range"], [1, 3])
        self.assertEqual(p["recommended_k"], 3)
        self.assertEqual(g.radius(g.width(3)), g.active[1])
        for k in [1, 2, 3, 4]:
            row = {"position": "closed edge", "k": k, "span_mm": g.width(k), "bound_mm": 0}
            classification = inspect(g, [row])["rows"][0]["contact"]
            self.assertEqual(classification == "inside-active-flank", k <= 3)

    def test_closed_gauge_and_flank_bounds_agree(self):
        base = gear()
        kwargs = {"active_radii_mm": [base.radius(base.width(3)), base.radius(base.width(5))],
                  "instrument_range_mm": [base.width(3), base.width(5)]}
        for lo, hi, gauge, flank in [
            (3, 5, kwargs["instrument_range_mm"], kwargs["active_radii_mm"]),
            (4, 4, [base.width(3) + 1e-8, base.width(5) - 1e-8], kwargs["active_radii_mm"]),
            (4, 4, kwargs["instrument_range_mm"],
             [base.radius(base.width(3)) + 1e-8, base.radius(base.width(5)) - 1e-8]),
        ]:
            g = gear(active_radii_mm=flank, instrument_range_mm=gauge)
            self.assertEqual(plan(g)["usable_k_range"], [lo, hi])
            for k in range(2, 7):
                self.assertEqual(g.contact(g.width(k)) == "inside-active-flank", lo <= k <= hi)

    def test_high_tooth_count_search_is_logarithmic(self):
        z = 2 ** 28
        r = z / 2
        g = gear(teeth=z, active_radii_mm=[r - .2, r + .2], instrument_range_mm=None)
        with patch.object(g, "width", wraps=g.width) as calls:
            p = plan(g)
            self.assertLess(calls.call_count, 75)
        lo, hi = p["usable_k_range"]
        for k in (lo, hi):
            self.assertEqual(g.contact(g.width(k)), "inside-active-flank")
        for k in (lo - 1, hi + 1):
            self.assertEqual(g.contact(g.width(k)), "outside-active-flank")


if __name__ == "__main__":
    unittest.main()
