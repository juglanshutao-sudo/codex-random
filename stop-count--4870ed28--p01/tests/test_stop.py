from fractions import Fraction as F
from itertools import product
import unittest

from stopcount import capped, estimates


class PathOracle(unittest.TestCase):
    def test_capped_against_ordered_paths(self):
        for cap in range(1, 8):
            for r in range(1, cap + 1):
                p = F(1, 3)
                weights = {}
                for path in product(range(2), repeat=cap):
                    k = 0
                    for t, vote in enumerate(path, 1):
                        k += vote
                        if k == r:
                            break
                    key = (t, k, 'hit' if k == r else 'cap')
                    mass = p**sum(path) * (1-p)**(cap-sum(path))
                    weights[key] = weights.get(key, 0) + mass
                outcomes = list(capped(r, cap, p))
                self.assertEqual(weights, {row[:3]: row[3] for row in outcomes})
                unbiased = sum(w * estimates(t,k,reason)[1] for t,k,reason,w in outcomes)
                self.assertEqual(unbiased, p)

    def test_two_tosses(self):
        rows = list(capped(1, 2, F(1,2)))
        self.assertEqual(sum(w * estimates(t,k,s)[0] for t,k,s,w in rows), F(5,8))


class StudyChecks(unittest.TestCase):
    def test_inverse_tail_and_geometric_mean(self):
        import math
        from stopcount import analyze
        rows, summary = analyze('inverse', 1, 0.5, limit=12)
        self.assertEqual(len(rows), 12)
        self.assertAlmostEqual(summary['tail_mass'], 2**-12)
        self.assertEqual(summary['mean_trials'], 2.0)
        self.assertLessEqual(abs(summary['bias_proportion'] - (math.log(2)-.5)),
                             summary['tail_mass'])

    def test_intervals(self):
        from stopcount import intervals
        stop, fixed, wald = intervals(3, 1, 'hit')
        self.assertAlmostEqual(stop[1], 1 - .025**.5)
        self.assertGreater(fixed[1], stop[1])
        self.assertEqual(intervals(1,1,'hit')[2], (1.0,1.0))
        self.assertEqual(intervals(7,0,'cap')[0], intervals(7,0,'cap')[1])

    def test_coverage_and_boundaries(self):
        from stopcount import analyze
        for p in (0, .2, .5, .8, 1):
            rows, s = analyze('capped', 3, p, cap=12)
            self.assertAlmostEqual(sum(row['mass'] for row in rows), 1.0)
            self.assertGreaterEqual(s['cover_stop'] + 1e-12, .95)
            self.assertAlmostEqual(s['bias_conditional'], 0.0)
            self.assertGreaterEqual(s['cover_fixed_cp'] + 1e-12, s['cover_stop'])
        with self.assertRaises(ValueError):
            analyze('inverse', 2, 0, limit=20)

    def test_closed_endpoint(self):
        from stopcount import analyze
        rows, _ = analyze('capped', 1, .025, cap=2)
        self.assertEqual(rows[0]['stop_covers'], 1)
        rows, _ = analyze('capped', 1, .02499999999999, cap=2)
        self.assertEqual(rows[0]['stop_covers'], 0)


class NumericalRegressions(unittest.TestCase):
    def test_representable_rare_states(self):
        from math import comb, isclose
        from stopcount import analyze
        expected = F(comb(300,170)*99**130, 100**300)
        fixed, _ = analyze('fixed',1,.01,cap=300)
        self.assertTrue(isclose(fixed[170]['mass'],float(expected),rel_tol=3e-13))
        capped_rows, _ = analyze('capped',170,.01,cap=300)
        hit = next(row for row in capped_rows if row['reason']=='hit' and row['t']==300)
        self.assertTrue(isclose(hit['mass'],float(expected*F(170,300)),rel_tol=3e-13))

    def test_nearly_certain_success_has_nonzero_tail(self):
        from math import isclose, comb
        from stopcount import analyze
        _, summary = analyze('inverse',60,.999,limit=80)
        expected = sum(F(comb(80,j)*999**j,1000**80) for j in range(60))
        self.assertTrue(isclose(summary['tail_mass'],float(expected),rel_tol=2e-13))

    def test_large_inverse_mean_serializes(self):
        import json
        from decimal import Decimal
        from stopcount import analyze
        _, summary = analyze('inverse',3,1e-310,limit=3)
        parsed = json.loads(json.dumps(summary,allow_nan=False))
        self.assertEqual(Decimal(parsed['mean_trials']), Decimal('3e310'))


class MatchedCost(unittest.TestCase):
    def test_budget_and_conditional_risks(self):
        from stopcount import analyze, matched_fixed
        _, sequential = analyze('capped', 3, .5, cap=12)
        rows, match = matched_fixed(sequential['mean_trials'], .5)
        high = F(1955,2048)
        self.assertEqual((match['n_low'],match['n_high']), (5,6))
        self.assertEqual(match['prob_high'], float(high))
        self.assertAlmostEqual(match['mse_proportion'], float(((1-high)/5+high/6)/4))
        self.assertAlmostEqual(sum(row['mixed_mass']*row['t'] for row in rows),
                               sequential['mean_trials'])
        for method in ('fixed_cp','wald'):
            direct = sum(row['mixed_mass']*row[method+'_covers'] for row in rows)
            self.assertAlmostEqual(match['cover_'+method], direct)

    def test_integer_design_and_unavailable_cost(self):
        from stopcount import matched_fixed
        rows, match = matched_fixed(6, .5)
        self.assertEqual((match['n_low'],match['n_high'],match['prob_high']), (6,6,0))
        self.assertAlmostEqual(match['mse_proportion'], 1/24)
        self.assertEqual(len(rows), 7)
        with self.assertRaisesRegex(ValueError, '512'):
            matched_fixed('3E+310',.5)
