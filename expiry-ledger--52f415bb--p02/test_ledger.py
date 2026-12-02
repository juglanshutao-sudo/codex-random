import unittest
from dataclasses import replace

import numpy as np
from experiment import fit, sample
from ledger import Ledger, Scenario
from probe import DEFAULT, run, unit_day


class Checks(unittest.TestCase):
    def setUp(self):
        self.s = replace(Scenario.read(DEFAULT), life=2, cap=2, days=5)

    def test_fraction_tree(self):
        self.assertEqual(run()["tiny_tree"]["False"]["tree_fraction"], "83927/5000")

    def test_full_fifo_kernel(self):
        b = Ledger(self.s)
        for q in range(self.s.cap+1):
            k = b.kernel(np.full(b.size,q)).toarray()
            self.assertTrue(np.allclose(k.sum(axis=0), 1))
            for i in range(b.size):
                z, state = divmod(i,b.n)
                expected = np.zeros(b.size)
                for d, p in zip(self.s.demand[z],self.s.probabilities[z]):
                    keep,lost,waste = unit_day(b.stock[state], d)
                    self.assertEqual(b.total[state], d-lost+waste+sum(keep))
                    dest = int(np.asarray(keep+(q,))@b.weights)
                    expected[dest+z*b.n] += p*self.s.persistence
                    expected[dest+(1-z)*b.n] += p*(1-self.s.persistence)
                np.testing.assert_allclose(expected,k[:,i],atol=1e-12)

    def test_order_arrives_tomorrow(self):
        s = replace(self.s, days=2, demand=[[2],[2]], probabilities=[[1],[1]])
        b = Ledger(s)
        value, rules = b.solve()
        self.assertEqual(value, 18)
        np.testing.assert_array_equal(b.evaluate(rules),[2,0,2,0,0])
        self.assertEqual(rules[-1].max(),0)

    def test_physical_units_agree_on_deterministic_case(self):
        s = replace(self.s,demand=[[2],[2]],probabilities=[[1],[1]])
        b = Ledger(s)
        policies = fit(b)
        draws = sample(b,policies,7,16)
        for key, policy in policies.items():
            np.testing.assert_allclose(draws[key].mean(axis=0),policy[2],atol=1e-12)

    def test_one_day(self):
        b = Ledger(replace(self.s,life=1,days=1))
        optimum, policy = b.solve()
        self.assertAlmostEqual(optimum,8*(0.7+3.4)/2)
        self.assertEqual(len(policy),1)

    def test_invalid(self):
        for change in ({"life":0},{"probabilities":[[1],[1]]},{"persistence":1.5},
                       {"purchase":-1},{"liquidation":"false"},{"demand":[[-1,0,1],[0,2,3]]}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                Ledger(replace(self.s,**change))


if __name__=="__main__":
    unittest.main()
