import unittest
from agreement import pair_rows
from council import prepare

class AgreementTests(unittest.TestCase):
    def test_observed_and_marginal_baseline_on_overlap_only(self):
        votes = [(str(i),w,l) for i,l in enumerate("AABB") for w in ["u","v"]]
        votes.extend([("4","u","B"),("4","z","A")])
        data=prepare(votes, [("0","A"),("1","A"),("2","B"),("3","B")])
        row,=pair_rows(data, min_overlap=2)
        self.assertEqual((row["joint_items"],row["agreements"]), (4,4))
        self.assertEqual(row["expected_independent_agreements"],2.0)
        self.assertEqual(row["anchor_expected_within_class"],4.0)
        self.assertEqual(row["anchor_supported"],4)
