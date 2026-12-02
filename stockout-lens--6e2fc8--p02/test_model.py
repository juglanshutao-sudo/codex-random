import unittest
from fractions import Fraction as F
from pathlib import Path
from model import fit, nearest_rank, read_rows, loss

FIXTURE = Path(__file__).parent / 'fixtures/ties.csv'


class ProductLimitTests(unittest.TestCase):
    def test_exactly_sold_out_tie_removed_before_event(self):
        got = fit(read_rows(FIXTURE), F(2,3))
        self.assertEqual(got['risk_table'], [
            dict(t=1, risk=3, exact=1, censored=1, cdf='1/3'),
            dict(t=2, risk=2, exact=1, censored=0, cdf='2/3'),
            dict(t=3, risk=0, exact=0, censored=1, cdf='2/3')])
        self.assertEqual(got['km'], 2)
        self.assertIsNone(fit(read_rows(FIXTURE), F(4,5))['km'])

    def test_no_censoring(self):
        vals = [0, 0, 1, 3, 4, 4, 7]
        for p in [F(i,10) for i in range(1,10)]:
            self.assertEqual(fit([(v,8) for v in vals],p)['km'], nearest_rank(vals,p))

    def test_no_exposure(self):
        got = fit([(0,0)] * 10,F(1,2))
        self.assertIsNone(got['km'])
        self.assertEqual(got['final_cdf'], '0')

    def test_independent_cross_product(self):
        # Full factorial census removes sampling fluctuation for every risk.
        demand, caps = [0,1,2,2,4], [0,1,2,3,5]
        cols = [(min(d,c),c) for d in demand for c in caps]
        for i in range(1,10):
            p = F(i,10)
            self.assertEqual(fit(cols,p)['km'], nearest_rank(demand,p))

    def test_order_loss_argmin(self):
        demand = [0, 1, 1, 2, 5, 13]
        for short, over in [(4,1),(2,3),(1,5)]:
            costs = [sum(loss(q,d,short,over) for d in demand) for q in range(15)]
            self.assertEqual(nearest_rank(demand,F(short,short+over)),costs.index(min(costs)))

    def test_identical_observations_different_optima(self):
        worlds = ([2,2,5,5,5], [2,2,80,80,80])
        obs = [[(min(d,5),5) for d in w] for w in worlds]
        self.assertEqual(obs[0],obs[1])
        self.assertEqual([nearest_rank(w,F(4,5)) for w in worlds],[5,80])
        self.assertIsNone(fit(obs[0],F(4,5))['km'])
