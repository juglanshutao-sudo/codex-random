import math
import sys
import unittest
from fractions import Fraction

from influence import evaluate, ranking, stations


class InfluenceTests(unittest.TestCase):
    def test_nonlocal(self):
        rows = stations(enumerate([2,10,-2,5]))
        r = evaluate(rows)[2]
        self.assertEqual([g for _,_,g,_ in r["changes"]],[2,Fraction(15,2),Fraction(15,2)])
        self.assertEqual((r["outside"],r["radius"],r["error"]),(1,1,Fraction(5,2)))

    def test_group_delete_and_order(self):
        rows = stations([(1,8),(0,4),(1,2),(2,0)])
        self.assertEqual([r.weight for r in rows],[1,2,1])
        deleted = evaluate(rows)[1]
        self.assertEqual([g for _,_,g,_ in deleted["changes"]],[2,2])
        summary=ranking(rows,detail=1)
        self.assertEqual(sum("survivors" in r for r in summary["ranking"]),1)
        self.assertEqual([r["maximum_displacement"] for r in summary["ranking"]],
                         sorted([r["maximum_displacement"] for r in summary["ranking"]],reverse=True))

    def test_ties_and_singletons(self):
        for values in [[4,4],[1,2],[1,1,1]]:
            result=ranking(stations(enumerate(values)))
            self.assertTrue(all(r["tied_maximum"] and not r["changed_survivors"] for r in result["ranking"]))

    def test_summary_and_selected_match_full_matrix(self):
        data = stations(enumerate([2,10,-2,5,5]))
        full = ranking(data)
        selected = ranking(data,2)
        summary = ranking(data,summary_only=True)
        for expanded,one,short in zip(full["ranking"],selected["ranking"],summary["ranking"]):
            self.assertEqual({k:v for k,v in expanded.items() if k!="survivors"},short)
            self.assertEqual(one, expanded if one["deleted"]==2 else short)
        self.assertFalse(any(r["changes"] for r in evaluate(data,keep_details=set())))

    def test_cancellation_extremes(self):
        pts=stations([(0,1e16),(0,1),(0,-1e16),(1,-1.)])
        self.assertEqual(pts[0].total,1)
        self.assertEqual(evaluate(pts)[0]["score"],1)
        m=sys.float_info.max
        out=ranking(stations([(0,m),(0,m),(1,-m)]))
        self.assertIsInstance(out["ranking"][0]["maximum_displacement"],str)

    def test_invalid(self):
        for data in [[],[(0,1)],[(0,math.nan),(1,1)]]:
            with self.assertRaises(ValueError):
                stations(data)
        with self.assertRaises(ValueError):
            ranking(stations([(0,1),(1,2)]),9)
