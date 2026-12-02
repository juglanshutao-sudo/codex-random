import math
import unittest

from almanac import audit, describe, sweep
from dynamics import Case, localized, projected
from oracle import Oracle


class ImpactTests(unittest.TestCase):
    def test_hand_computed_dyadic_impacts(self):
        case = Case(1, 2, .5, .09)
        oracle = Oracle(1, 2, .5)
        for i, time in enumerate((1, 2, 2.5, 2.75), 1):
            self.assertEqual(oracle.hit(i), (time, 2 * (1 / 4)**i))
            self.assertEqual(localized(case).hits[i-1].t, time)
        self.assertEqual(localized(case).rest_time, 3)
        self.assertEqual(oracle.rest(), 3)

    def test_first_projected_energy_matches_grid_delay(self):
        for step in (.31, .13, .06, .027):
            case = Case(.5, 1, .85, step)
            first = projected(case).hits[0]
            n = math.ceil(1 / step)
            self.assertAlmostEqual(first.t, n * step)
            self.assertAlmostEqual(first.after ** 2 / 2, .5 * (.85 * n * step)**2)
            self.assertGreater(first.penetration, 0)

    def test_no_duplicate_impacts_for_inelastic_drop(self):
        for solver in (localized, projected):
            run = solver(Case(1, 2, 0, .3))
            self.assertEqual(len(run.hits), 1)
            self.assertEqual((run.final_height, run.final_velocity), (0, 0))

    def test_elastic_control_and_tail_semantics(self):
        for solver in (localized, projected):
            run = solver(Case(1, 2, 1, .25))
            self.assertIsNone(run.rest_time)
            self.assertEqual([h.t for h in run.hits], list(range(1, 16, 2)))
        run = localized(Case(1, 2, .85, .25))
        self.assertLess(run.tail_start, run.rest_time)
        self.assertEqual((run.final_height, run.final_velocity), (0, 0))

    def test_scale_similarity(self):
        for solver in (localized, projected):
            first = solver(Case(.5, 1, .85, .13))
            scaled = solver(Case(2, 4, .85, .13))
            self.assertEqual(len(first.hits), len(scaled.hits))
            for a, b in zip(first.hits, scaled.hits):
                self.assertAlmostEqual(a.t, b.t)
                self.assertAlmostEqual(a.after * 4, b.after)

    def test_invalid_parameters(self):
        for args in ((0, 2, .85, .25), (1, -2, 1, .25), (1, 2, 1.01, .25),
                     (1, 2, 0, math.inf), (1, 2, .5, 1e-12)):
            with self.assertRaises(ValueError):
                Case(*args)

    def test_preregistered_audit_rejects_tampered_time(self):
        rows = [r for label, case in sweep() for r in describe(label, case)[0]]
        self.assertTrue(all(audit(rows).values()))
        rows[0]["max8_time_error_t0"] = .001
        self.assertFalse(audit(rows)["all_localized_first_eight"])


if __name__ == '__main__':
    unittest.main()
