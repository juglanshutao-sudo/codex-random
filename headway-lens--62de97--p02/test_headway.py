import itertools
import unittest
from fractions import Fraction as F
import headway as h


class Checks(unittest.TestCase):
    def test_formula_and_majorization(self):
        for gaps in itertools.product(range(1,5), repeat=3):
            for budget in (F(1,3), 1, 8):
                row=h.analyze(gaps,F(2,3),budget,'uniform',1,0)
                self.assertEqual(row['before_mean'], F(sum(x*x for x in gaps), 2*sum(gaps)))
                self.assertLessEqual(row['after_mean'], row['before_mean'])
                self.assertLessEqual(row['max_move'],budget)
    def test_wrap_and_departure(self):
        self.assertEqual(h.wait(-1,[0,3],10),1)
        self.assertEqual(h.wait(13,[0,3],10),0)
        self.assertEqual(h.wait(F(13,2),[0,3],10),F(7,2))
    def test_analytic_counterexample(self):
        r=h.analyze([2,8,2,8],F(1),3,'old-info',1,0)
        self.assertEqual((r['delta_mean'],r['share_worse'],r['after_p95']), (F(3,2),F(1,2),F(39,10)))
        r=h.analyze([2,8,2,8],F(1),3,'updated-info',1,0)
        self.assertEqual((r['delta_mean'],r['share_worse']), (0,0))
    def test_atoms_and_quantile(self):
        parts=[(0,2,F(1,2)),(1,1,F(1,2))]
        self.assertEqual(h.quantile(parts,F(3,4)),1)
        self.assertEqual(h.quantile(parts,F(7,8)),F(3,2))
    def test_one_bus_period_long_window(self):
        for model in h.MODELS:
            r=h.analyze([7],1,0,model,7,77)
            self.assertEqual((r['delta_mean'],r['share_worse']), (0,0))
    def test_invalid(self):
        for g,s,b in [([],1,5),([1,0],1,2),([3],2,2),([2],1,-2)]:
            with self.assertRaises(ValueError):
                h.timetable(g,s,b)


if __name__=='__main__':
    unittest.main()
