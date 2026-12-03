"""Exact arithmetic, independent oracles, CLI and error-handling regressions."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from fractions import Fraction

import sympy as sp
from sympy.concrete.gosper import gosper_term

from engine import n, poly, normal_form
from ledger import run
from verify import check

BASE = Path(__file__).resolve().parent


class Workbook(unittest.TestCase):
    def test_external_oracle(self):
        terms = [1/(n*(n+1)), 1/n, sp.factorial(n), n*sp.factorial(n),
                 (4*n+1)*sp.factorial(n)/sp.factorial(2*n+1),
                 sp.binomial(2*n,n), n**4, 3**n*n**2, (-1)**n/(2*n+1),
                 (n+1)/(n*n+1), 1/(n**2+1)-1/((n+2)**2+1)]
        for term in terms:
            with self.subTest(term=str(term)):
                ratio = sp.hypersimp(term, n)
                report = run(str(ratio))
                oracle = gosper_term(term, n)
                self.assertEqual(report["status"], "no_solution" if oracle is None else "certified")
                if oracle is not None:
                    self.assertTrue(check(report["proof"]))

    def test_positive_family(self):
        # Manufacture known R polynomials and rational functions; require an identity.
        for a in range(-2, 3):
            for b in (1, 3):
                multiplier = (n*n+a*n+b)/(n+2)
                ratio = sp.cancel((1+multiplier)/multiplier.subs(n,n+1))
                self.assertTrue(check(run(str(ratio))["proof"]))

    def test_normal(self):
        factors = [(n+2)**2+1, (n+3)**2, (n+1)]
        r = sp.cancel(sp.prod(factors)/((n*n+1)*n**2))
        p, q = map(poly, r.as_numer_denom())
        a,b,c = normal_form(p,q)
        self.assertEqual(p*b*c, q*a*c.shift(1))
        for k in range(10):
            self.assertEqual(a.gcd(b.shift(k)).degree(), 0)
        self.assertEqual(a.gcd(c).degree(), 0)
        self.assertEqual(b.gcd(c.shift(1)).degree(), 0)

    def test_endpoint(self):
        report = run("n/(n+2)", [-4,-2], "1/12")["interval"]
        self.assertEqual(report["status"], "verified")
        total = sum(Fraction(1,i*(i+1)) for i in range(-4,-1))
        self.assertEqual(str(total), report["endpoint_sum"])
        report = run("n/(n+2)", [-4,-1], "1/12")["interval"]
        self.assertEqual(report["blocked_index"], -2)
        self.assertNotIn("direct_sum", report)
        # R(0) and the outgoing ratio both have poles; no outgoing step needed.
        report = run("(n+1)^2/n",[0,0],"0")["interval"]
        self.assertEqual((report["status"], report["direct_sum"]), ("direct_only","0"))
        self.assertEqual(report["multiplier_poles"], [0])

    def test_negative(self):
        self.assertEqual(run("n+1")["candidate_degrees"], [])
        out = run("n/(n+1)", [1,5], "1")
        self.assertEqual((out["rank"],out["augmented_rank"]), (0,1))
        self.assertEqual(out["interval"]["direct_sum"], "137/60")

    def test_input(self):
        for bad in ("", "m", "1/(n-n)", "n^1000", "9**n", "True", "0",
                    "n/(n+1000)", "(n+1000)/n", 'open("x")', "n+0.5"):
            with self.subTest(bad=bad):
                self.assertEqual(run(bad)["status"], "unsupported")
        for span, seed in [([0,0],None), ([9,8],"2"), ([1,1001],"1"),
                           ([0,1],"1/0"), ([0,1],"nan"), ([0,1],"1.2")]:
            self.assertEqual(run("1", span, seed)["interval"]["status"],"unsupported")

    def test_checker_rejects_modified_proof(self):
        proof = run("2")["proof"]
        self.assertTrue(check(proof))
        for key, part in [("ratio","num"), ("multiplier","den")]:
            tampered = copy.deepcopy(proof)
            tampered[key][part][0] = "42"
            self.assertFalse(check(tampered))

    def test_demo_and_cli(self):
        examples = json.loads((BASE/"examples/cases.json").read_text())
        for case, status, total in zip(examples,
              ["verified","verified","verified","direct_only","verified","singular_recurrence"],
              ["40319","12/13","55/81","137/60","3/4",None], strict=True):
            report = run(case["ratio"], case["range"], case["first"])["interval"]
            self.assertEqual(report["status"], status)
            self.assertEqual(report.get("direct_sum"), total)
        cli = subprocess.run([sys.executable, str(BASE/"ledger.py"), "solve","(4*n+5)/(2*(4*n+1)*(2*n+3))",
                              "--range","0","4","--first","1"], capture_output=True, check=True)
        report = json.loads(cli.stdout)
        self.assertTrue(check(report["proof"]))
        self.assertEqual(report["interval"]["endpoint_sum"],"30239/15120")


if __name__ == "__main__":
    unittest.main(verbosity=2)
