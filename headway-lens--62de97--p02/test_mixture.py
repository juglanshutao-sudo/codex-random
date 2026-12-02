import unittest
from fractions import Fraction as F
from headway import timetable
from mixture import break_even, changes, summarize


class CohortMix(unittest.TestCase):
    def setUp(self):
        self.data = changes(timetable([2,8,2,8],1,3),1)

    def test_mean_neutral_policy_harms_known_share(self):
        row = summarize(self.data, F(3,8),F(0))
        self.assertEqual(row['delta_mean'],0)
        self.assertEqual(row['share_worse'],F(5,16))
        # At w>4 all stale riders are already included, uniform-after CDF=w/5.
        self.assertEqual(row['after_p95'],F(23,5))
        # At w>2 old uniform tail = 2*(8-w)/20, all stale riders already included.
        self.assertEqual(row['before_p95'],F(36,5))

    def test_affine_frontier(self):
        for updated in [F(0), F(1,3), F(1,2), F(1)]:
            stale = (1-updated)*F(3,8)
            self.assertEqual(F(break_even(self.data, updated)),stale)
            self.assertEqual(summarize(self.data,stale,updated)['delta_mean'],0)

    def test_flat_change(self):
        flat = changes(timetable([3,3,3],1,3),1)
        self.assertEqual(break_even(flat,F(1,2)),'all')

    def test_arrival_atoms(self):
        data = changes(timetable([2,8,2,8],1,3),0)
        row = summarize(data,F(1),F(0))
        self.assertEqual((row['before_p95'], row['after_p95']), (0,3))

    def test_invalid_total(self):
        with self.assertRaises(ValueError):
            summarize(self.data,F(3,4),F(3,4))
