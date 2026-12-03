import copy
import unittest

from records import load
from residue import omission_report


class OmissionTests(unittest.TestCase):
    def test_corrupt_training_row_can_be_localized(self):
        data = load("examples/overlap-growth.json")
        data["images"][2]["residue"] += 1
        snapshot = copy.deepcopy(data)
        result = omission_report(data)
        self.assertEqual(result["baseline_reason"], "crt_conflict")
        feasible = [r for r in result["trials"] if r["status"] == "certified"]
        self.assertEqual([(r["row"], r["fraction"]) for r in feasible], [(3, [-7, 11])])
        self.assertEqual(data, snapshot)

    def test_holdout_omission_stays_in_its_own_role(self):
        result = omission_report(load("examples/corrupt-holdout.json"))
        self.assertEqual(result["baseline_reason"], "holdout_failure")
        feasible = [r for r in result["trials"] if r["status"] == "certified"]
        self.assertEqual([(r["group"], r["fraction"]) for r in feasible], [("holdouts", [-37, 19])])

    def test_only_training_row_and_ambiguous_repairs(self):
        data = dict(max_num=2, max_den=1, images=[dict(modulus=11,residue=1)], holdouts=[])
        self.assertEqual(omission_report(data)["trials"][0]["status"], "untestable")
        data["images"].append(dict(modulus=11, residue=2))
        results = omission_report(data)["trials"]
        self.assertEqual([r["fraction"] for r in results], [[2, 1], [1, 1]])


if __name__ == "__main__":
    unittest.main()
