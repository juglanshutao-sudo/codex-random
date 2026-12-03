"""Audit finite-horizon Bernstein coefficients without using their construction."""
import csv
import itertools
import json
import unittest
from fractions import Fraction as F
from pathlib import Path

from certificate import conditional_costs, evaluate, root_certificate
from model import mean_gap

ROOT = Path(__file__).resolve().parent


def enumerate_masks(weights, order, steps):
    """Enumerate every copy mask and every possible sequence of fresh identities."""
    inputs = range(len(weights))
    mass = [F(0)]*steps
    totals = [F(0)]*steps
    for mask in itertools.product((0,1),repeat=steps-1):
        copies = sum(mask)
        for fresh in itertools.product(inputs,repeat=steps-copies):
            probability = F(1)
            for x in fresh:
                probability *= F(weights[x],sum(weights))
            source = iter(fresh)
            request = None
            mtf, transpose = list(order), list(order)
            gap = 0
            for copy in (0, *mask):
                if not copy:
                    request = next(source)
                i, j = mtf.index(request), transpose.index(request)
                gap += i-j
                mtf.insert(0,mtf.pop(i))
                transpose.insert(max(0,j-1),transpose.pop(j))
            mass[copies] += probability
            totals[copies] += probability*gap/steps
    return [a/b for a,b in zip(totals,mass)]


class Certificates(unittest.TestCase):
    def test_every_copy_mask(self):
        for w,initial in [((6,3,1),(0,1,2)),((0,2,1,3),(3,1,0,2))]:
            for t in range(1,6):
                m = conditional_costs(w,initial,t,"mtf")
                s = conditional_costs(w,initial,t,"transpose")
                self.assertEqual([a-b for a,b in zip(m,s)],enumerate_masks(w,initial,t))

    def test_model_polynomial_identity_sixty_points(self):
        with (ROOT/"demo/principal/bernstein.csv").open() as stream:
            gap = [F(row["gap"]) for row in csv.DictReader(stream)]
        for k in range(60):
            rho = F(k,59)
            self.assertEqual(evaluate(gap,rho),mean_gap((6,3,1),rho,(0,1,2),60))
        self.assertTrue(all(x>0 for x in gap[:12]))
        self.assertTrue(all(x<0 for x in gap[12:]))
        cert = json.loads((ROOT/"demo/principal/certificate.json").read_text())
        self.assertEqual(root_certificate(gap,8),cert)
        self.assertEqual(cert["interior_count"],1)
        bracket = cert["unique_interior_bracket"]
        self.assertGreater(F(bracket["lo_gap"]),0)
        self.assertLess(F(bracket["hi_gap"]),0)

    def test_endpoint_zero_and_upper_bound(self):
        def check(coeff):
            return root_certificate(list(map(F,coeff)),12)
        c = check([0,1,-1,0])
        self.assertTrue(c["zero_at_0"] and c["zero_at_1"])
        self.assertEqual(c["interior_count"],1)
        self.assertEqual(c["unique_interior_bracket"]["lo"],"1/2")
        self.assertEqual(c["unique_interior_bracket"]["hi"],"1/2")
        c = check([1,-1,1])
        self.assertEqual((c["status"],c["interior_count_upper"],c["interior_count_parity"]),
                         ("upper_bound",2,0))
        self.assertEqual(check([0,0,0])["status"],"identically_zero")
        self.assertEqual(check([0,1,0])["interior_count"],0)

    def test_same_realized_counts(self):
        # The two words have exactly two 0s, one 1 and one 2.
        examples = [((0,2,0,1),(9,8)),((1,2,0,0),(9,10))]
        for word,pair in examples:
            self.assertEqual(sorted(word),[0,0,1,2])
            costs = []
            for front in (True, False):
                order = [0,1,2]
                cost = 0
                for x in word:
                    i = order.index(x)
                    cost += i+1
                    order.insert(0 if front else max(0,i-1),order.pop(i))
                costs.append(cost)
            self.assertEqual(tuple(costs),pair)


if __name__ == "__main__":
    unittest.main(verbosity=2)
