import copy
import itertools
import unittest
from ring import analyze
from replay import check


class SchedulerChoice(unittest.TestCase):
    def test_selected_state_in_globally_bounded_ring(self):
        self.assertIsNone(analyze(4, 4)["selected"])
        row = analyze(4, 4, [0]*4)["selected"]
        self.assertEqual((row["start"], row["fastest"]["moves"], row["worst_steps"]), ([0]*4, [], 0))
        with self.assertRaises(ValueError):
            analyze(4, 4, [9]*4)

    def test_mislabeled_recovery(self):
        document = copy.deepcopy(analyze(4, 4)["witness"])
        document["frames"] = document["frames"][-2:]
        document["moves"] = document["moves"][-1:]
        with self.assertRaisesRegex(ValueError, "13"):
            check(document)
        document["kind"] = "walk"
        self.assertEqual(check(document), 1)

    def test_all_five_node_ternary_starts(self):
        counts = [0, 0]
        for state in itertools.product(range(3), repeat=5):
            row = analyze(5, 3, list(state))["selected"]
            self.assertEqual(row["fastest"]["frames"][0]["state"], list(state))
            check(row["fastest"])
            if row["worst_steps"] is None:
                counts[0] += 1
                check(row["prefix"])
                check(row["cycle"])
                self.assertEqual(row["prefix"]["frames"][-1], row["cycle"]["frames"][0])
            else:
                counts[1] += 1
                self.assertEqual(check(row["slowest"]), row["worst_steps"])
                self.assertLessEqual(check(row["fastest"]), row["worst_steps"])
        self.assertEqual(counts, [27, 216])
