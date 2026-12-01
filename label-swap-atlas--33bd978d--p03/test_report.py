import unittest

from lab import aggregate


class ReportTest(unittest.TestCase):
    def test_quartiles_and_stronger_control(self):
        rows=[]
        for i,(greedy,swap,degree,optimum) in enumerate([(1,2,1,2),(2,2,2,3),(2,2,3,4)]):
            methods={m:{"count":count,"ns":[1]} for m,count in zip(
                    ("first_fit","swap","low_degree","exact"),(greedy,swap,degree,optimum))}
            rows.append({"name":str(i), "methods":methods, "build_ns":[1]})
        summary=aggregate(rows)
        self.assertEqual(summary["remaining_gap_quartiles"], [0.5,1,1.5])
        self.assertEqual(summary["swap_vs_low_degree"], {"wins":1,"ties":1,"losses":1})
