import unittest
from collections import Counter
import foundry


class Arithmetic(unittest.TestCase):
    def test_known_balanced_cycle(self):
        dice = [[9, 5, 1], [8, 4, 3], [7, 6, 2]]
        for a, b in zip(dice, dice[1:] + dice[:1]):
            self.assertEqual(foundry.match(a, b), (5, 0, 4))

    def test_repeated_faces_and_different_sizes(self):
        self.assertEqual(foundry.match([1, 2], [1, 2, 3]), (1, 2, 3))
        self.assertEqual(foundry.match([2, 2, 2], [1, 2, 2]), (3, 6, 0))

    def test_bounded_search_and_inventory(self):
        spec = {"sizes":{"A":3,"B":3,"C":3},"inventory":list(range(1,10)),
                "edges":[["A","B"],["B","C"],["C","A"]],"rule":"majority"}
        self.assertEqual(foundry.solve(spec, 1)["status"], "budget")
        result = foundry.solve(spec, 5000)
        self.assertEqual(result["status"], "solved")
        self.assertEqual(Counter(sum(result["faces"].values(), [])), Counter(spec["inventory"]))
        for a, b in spec["edges"]:
            self.assertGreater(foundry.match(result["faces"][a], result["faces"][b])[0], 4)
        self.assertEqual(foundry.solve({**spec,"inventory":[1]*9},100)["status"], "exhausted")

if __name__ == "__main__":
    unittest.main()
