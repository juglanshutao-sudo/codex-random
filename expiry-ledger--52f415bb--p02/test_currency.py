import unittest
from ledger import Ledger, Scenario
from experiment import fit

class CostUnits(unittest.TestCase):
    def test_action_and_targets_invariant_under_change_of_unit(self):
        for scale in (1e-12,1.,1e9):
            scenario=Scenario(life=1,cap=1,days=3,persistence=.5,
                              demand=[[1],[1]],probabilities=[[1],[1]],
                              purchase=scale,holding=0.,shortage=8*scale,
                              expiry=10*scale,liquidation=False)
            for _,rules,metrics in fit(Ledger(scenario)).values():
                self.assertEqual(rules[0][0],1)
                self.assertAlmostEqual(metrics @ scenario.weights()/scale,10.)
