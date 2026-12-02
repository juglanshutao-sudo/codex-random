import unittest
from audit import verify
from margin import margins
from model import InputError, parse
from optimizer import solve
from test_night_queue import manifest, target


class Margins(unittest.TestCase):
    def test_duplicate_window_index_and_delayed_start(self):
        night=parse(manifest([target("A",2,[[0,5],[0,5]])]))
        plan=solve(night)
        next(s for s in plan["timeline"] if s["kind"]=="expose")["window_index"]=1
        with self.assertRaises(InputError): verify(night,plan)

    def test_disjoint_windows_and_suffix(self):
        night=parse(manifest([target("A",2,[[0,2],[4,8]]),target("B",2,[[2,7],[8,9]])]))
        plan=solve(night)
        self.assertEqual(plan["route"],["A","B"])
        self.assertEqual([r["latest_start_s"] for r in margins(night,plan)], [0,5])
        self.assertEqual([r["start_margin_s"] for r in margins(night,plan)], [0,3])
