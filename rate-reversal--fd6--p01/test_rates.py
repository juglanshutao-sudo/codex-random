import io
import itertools
import json
from pathlib import Path
from fractions import Fraction as F
import unittest

from rates import Cell, Row, audit, load_table, certificate
from study import trial

HERE = Path(__file__).resolve().parent


class AuditTests(unittest.TestCase):
    def test_simpson_control(self):
        with (HERE/"examples/reversal.csv").open() as stream:
            result = audit(load_table(stream))
        self.assertTrue(result["strict_simpson_reversal"])
        self.assertEqual(result["crude"]["difference"], F(-43,110))
        self.assertEqual(result["kitagawa"], {"within": F(1,10), "composition": F(-27,55)})
        self.assertEqual(result["standardized"]["lower"], F(1,10))

    def test_omitted_weight_has_no_effect(self):
        none, all_, never = Cell(0,0), Cell(3,3), Cell(0,20)
        result = audit([Row("x",F(0),none,all_),Row("y",F(13),all_,never)])
        self.assertEqual(result["standardized"]["sign"], "positive")
        self.assertEqual(result["standardized"]["lower"], result["standardized"]["upper"])
        self.assertIsNone(result["kitagawa"])

    def test_empty_populations(self):
        result = audit([Row("x",F(1),Cell(0,0),Cell(0,0))])
        self.assertEqual((result["standardized"]["lower"],result["standardized"]["upper"]), (-1,1))
        self.assertIsNone(result["crude"]["difference"])
        self.assertIsNone(result["strict_simpson_reversal"])

    def test_complete_and_multimask_corners(self):
        scores = [F(1,3),F(2,5),F(0),F(2,7),F(1),F(1,2)]
        weights = [F(1,7),F(4,7),F(2,7)]
        for masked in itertools.product((False,True), repeat=6):
            cells = [Cell(0,0) if m else Cell(s.numerator,s.denominator) for s,m in zip(scores, masked)]
            result = audit([Row(str(i),weights[i],cells[i],cells[i+3]) for i in range(3)])
            attained = []
            for corner in itertools.product((0,1), repeat=sum(masked)):
                it = iter(corner)
                completion = [next(it) if m else s for m,s in zip(masked,scores)]
                attained.append(sum(w*(completion[i]-completion[i+3]) for i,w in enumerate(weights)))
            self.assertEqual((result["standardized"]["lower"],result["standardized"]["upper"]),
                             (min(attained),max(attained)))
            if not any(masked):
                self.assertEqual(sum(result["kitagawa"].values()),result["crude"]["difference"])

    def test_equal_touching_and_ties(self):
        for interval, expected in [((0,0),"zero"), ((0,1),"abstain"), ((-1,0),"abstain")]:
            self.assertEqual(certificate(*interval), expected)
        result = audit([Row("x",F(3),Cell(1,2),Cell(50,100))])
        self.assertFalse(result["strict_simpson_reversal"])
        self.assertEqual(result["standardized"]["sign"], "zero")

    def test_known_counterexample_to_filling(self):
        row = trial((4,1,3,0),2,0)
        self.assertEqual((row["zero_fill_call"], row["truth_sign"], row["bounds_call"]),
                         ("negative","positive","abstain"))

    def test_invalid_tables(self):
        header = "stratum,weight,a_events,a_total,b_events,b_total\n"
        for text in [header, "stratum\nx\n", header+"x,0,1,2,0,3\n",header+"x,1,2,1,3,4\n",
                     header+"x,1,1,0,0,2\n", header+"x,-1,1,2,0,4\n", header+"x,1,0,1,0,1\nx,1,0,1,0,1\n",
                     header+"x,1,0,1,0,1,extra\n", header+"x,1/0,0,1,0,1\n"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_table(io.StringIO(text))


if __name__ == "__main__":
    unittest.main()
