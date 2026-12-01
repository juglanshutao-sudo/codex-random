import unittest
from alternatives import counterfactual

class AssignmentWitness(unittest.TestCase):
    def test_alternate_reassigns_both_rows(self):
        before, after, loss = counterfactual([[.95,.9],[.89,.88]], 0)
        self.assertEqual(before, {(0,0),(1,1)})
        self.assertEqual(after, {(0,1),(1,0)})
        self.assertAlmostEqual(loss, .04)

    def test_tie_and_abstention(self):
        self.assertAlmostEqual(counterfactual([[.9,.9]],0)[2],0)
        self.assertEqual(counterfactual([[.7]],0),({(0,0)},set(),.7))
        with self.assertRaisesRegex(ValueError, "no current suggestion"):
            counterfactual([[0]],0)
