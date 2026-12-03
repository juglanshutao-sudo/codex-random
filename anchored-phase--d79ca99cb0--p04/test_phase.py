import json
from pathlib import Path
import unittest

import phase


def fixture(name):
    return json.loads((Path(__file__).parent / "examples" / f"{name}.json").read_text())


class Cases(unittest.TestCase):
    def test_late_anchor_repairs_dropout(self):
        result = phase.solve(fixture("dropout"))
        self.assertEqual(result["status"], "unique")
        self.assertEqual(result["witnesses"][0]["angle"], [0, 90, 290, 390])

    def test_identical_observations_support_two_turn_labels(self):
        result = phase.solve(fixture("ambiguous"))
        self.assertEqual(result["status"], "ambiguous")
        self.assertEqual(result["labels"], [[0], [-1, 0], [0]])
        self.assertEqual({w["angle"][1] for w in result["witnesses"]}, {-180, 180})

    def test_shared_noise_cannot_be_spent_twice(self):
        self.assertEqual(phase.solve(fixture("inconsistent"))["status"], "infeasible")

    def test_noise_across_wrap(self):
        result = phase.solve(fixture("noisy"))
        self.assertEqual(result["labels"], [[-1], [0], [0], [0]])
        self.assertEqual(result["feasible_angles"][1], [[2, 2]])

    def test_interior_anchor_and_negative_rotation(self):
        case = dict(period=12, speed=3, error=0, times=[1, 2, 3, 4],
                    wrapped=[2, 0, 10, 8], anchors=[[1, 0]])
        self.assertEqual(phase.solve(case)["witnesses"][0]["angle"], [2, 0, -2, -4])

    def test_unanchored_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "anchor"):
            phase.solve(dict(fixture("ambiguous"), anchors=[]))


if __name__ == "__main__":
    unittest.main()
