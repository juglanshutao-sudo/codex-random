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


class CertifiedThreshold(unittest.TestCase):
    def test_decimal_reference_edge(self):
        from crossover import truth_value
        q = F(1,3)
        ref, _ = truth_value(q, "log", 1)
        lo = sum((-q)**j / (j+1) for j in range(200))
        hi = lo + q**200 / 201
        self.assertLess(ref, lo)
        for threshold, hit in [(ref, None), (lo, None), (hi, 1)]:
            self.assertEqual(analyse(q, "log", 1, threshold - F(1,2))["first_within_tolerance"]["euler"], hit)

    def test_rational_endpoint_is_included(self):
        self.assertEqual(analyse(F(1,2), "geom", 1, F(1,6))["first_within_tolerance"]["euler"], 1)

    def test_zero_error(self):
        row = analyse(F(1,3), "geom", 33)["rows"][-1]
        self.assertEqual((row["euler"]["total"], row["binary_ratio"], row["binary_winner"]), ("0", "0", "euler"))

    def test_normal_log_tolerance(self):
        self.assertEqual(analyse(F(1,3), "log", 32, F("1e-6"))["first_within_tolerance"], {"direct": 11, "euler": 18})


class BudgetStudy(unittest.TestCase):
    def test_log_switch_certificates(self):
        from budget_study import remainder_bounds
        q = F(11,20)
        rows = analyse(q, "log", 16)["rows"]
        for n in range(1,17):
            (dlo,dhi),(elo,ehi) = remainder_bounds(q,n)
            if n < 10:
                self.assertGreater(elo, dhi)
                expected = "direct"
            else:
                self.assertLess(ehi, dlo)
                expected = "euler"
            self.assertEqual((rows[n-1]["trunc_winner"],rows[n-1]["binary_winner"]), (expected,expected))

    def test_half_boundary(self):
        from budget_study import remainder_bounds
        for n in (16,32,64,80):
            (dlo,dhi),(elo,ehi) = remainder_bounds(F(1,2),n)
            self.assertLess(elo/dhi, 3)
            self.assertGreater(ehi/dlo, 2)
            self.assertGreater(elo, dhi)
            self.assertLess(ehi/dlo,3)

    def test_crvz_published_coefficients(self):
        from budget_study import crvz
        for weights, d in [([2],3), ([16,-8],17), ([98,-80,32],99), ([576,-544,384,-128],577)]:
            for k,w in enumerate(weights):
                terms = [F(i == k) for i in range(len(weights))]
                self.assertEqual(crvz(terms), (F(w,d),d))
