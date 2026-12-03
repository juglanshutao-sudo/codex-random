from fractions import Fraction as F
import unittest
from weigh import analyze, fraction_text


class WeighTests(unittest.TestCase):
    def case(self, **extra):
        return analyze(dict({"m":3, "coefficients":[0,1]}, **extra))

    def test_nist(self):
        self.assertEqual(self.case(m=2, scheme="ab")["observed_bias"], -1)
        self.assertEqual(self.case(m=2, scheme="abba")["observed_bias"], 0)

    def test_moments(self):
        result = self.case()
        self.assertEqual(result["order"], "ABBABAAB")
        pairs = [(m["sum_A"], m["sum_B"]) for m in result["moments"]]
        self.assertEqual(pairs, [(4,4),(14,14),(70,70),(368,416)])
        self.assertEqual(result["first_nonzero"], 3)
        self.assertEqual(self.case(scheme="abba", coefficients=[0,0,1])["observed_bias"], 2)

    def test_raw_rows(self):
        result = self.case(m=2, scheme="ABBA", times=[0,1,2,"7/2"],
                           coefficients=[0,"2/3"], A="21/2", B=10)
        self.assertEqual([r["reading"] for r in result["readings"]],
                         [F(21,2),F(32,3),F(34,3),F(77,6)])
        self.assertEqual(result["observed_bias"], F(1,6))
        self.assertTrue(result["certificate_matches"])

    def test_delay(self):
        for m in range(2,7):
            for delta in ["0","1/100","1/4","999/1000"]:
                result = self.case(m=m, coefficients=[17,"-3/4"], a_delay=delta, A="1/2", B="17/5")
                self.assertEqual(result["observed_bias"], F(-3,4)*F(delta))
                self.assertTrue(result["certificate_matches"])

    def test_large_fraction_wire(self):
        n = 10**4400
        self.assertEqual(fraction_text(F(-n, n+1)), "-"+"1"+"0"*4400+"/"+"1"+"0"*4399+"1")

    def test_transition_delay(self):
        result = self.case(times=[0,1,2,"13/4",4,"21/4",6,7])
        self.assertEqual(result["observed_bias"], F(1,8))
        self.assertEqual(self.case(a_delay="1/4")["observed_bias"], F(1,4))

    def test_bad_inputs(self):
        for fields in [{"m":True},{"m":1},{"m":7},{"scheme":"AAAAAAAB"},{"scheme":"AAB"},
                       {"times":[0]*8},{"times":[0,1]},{"a_delay":"1"},{"a_delay":"1/0"},
                       {"times":list(range(8)), "a_delay":0},{"coefficients":[]},{"typo":2}]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.case(**fields)


if __name__ == "__main__":
    unittest.main()
