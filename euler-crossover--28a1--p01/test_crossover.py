import unittest
from decimal import Decimal, localcontext
from crossover import F, analyse


class SameBudget(unittest.TestCase):
    def test_signed_remainders_and_ledger(self):
        for q in map(F, ["1/5", "1/3", "4/5"]):
            for row in analyse(q, "geom", 64)["rows"]:
                k = row["n"]
                for m, residual in (("direct", -(-q)**k / (1+q)), ("euler", -((1-q)/2)**k / (1+q))):
                    d = row[m]
                    self.assertEqual(F(d["trunc_exact"]), residual)
                    self.assertEqual(F(d["rounding_exact"]) + residual, F(float(d["binary64"])) - 1/(1+q))
                self.assertEqual(row["euler_differences"], k*(k-1)//2)

    def test_log_reference(self):
        # A separate sign-alternating series provides an independent bracket.
        q = F(1, 3)
        pair = analyse(q, "log", 48)["rows"][-1]
        low = sum((-q)**k / (k+1) for k in range(140))
        high = low + q**140 / 141
        with localcontext() as ctx:
            ctx.prec = 90
            for m in ("direct", "euler"):
                approx = F(pair[m]["rational"])
                middle = approx - (high + low)/2
                expected = Decimal(middle.numerator)/Decimal(middle.denominator)
                self.assertLess(abs(Decimal(pair[m]["trunc"]) / expected - 1), Decimal("1e-8"))

    def test_equal_and_counterexample(self):
        self.assertEqual(analyse(F(1,3), "geom", 4)["rows"][-1]["trunc_winner"], "tie")
        self.assertEqual(analyse(F(1,3), "log", 4)["rows"][-1]["trunc_winner"], "direct")

    def test_tolerance(self):
        r = analyse(F(4,5), "geom", 16, F("1e-6"))
        self.assertEqual(r["first_within_tolerance"], {"euler": 6, "direct": None})

    def test_invalid(self):
        for args in [(F(0), "geom", 4), (F(1), "log", 32), (F(1,2), "log", 0), (F(1,2), "log", 3, F(0))]:
            with self.assertRaises(ValueError):
                analyse(*args)
