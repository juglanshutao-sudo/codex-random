import copy
from itertools import combinations
import unittest
from mint import Board, check_proof, describe, legal_oracle, make_proof, restore


def position(cap, moves):
    return restore({"format": "mint-gap/1", "limit": cap, "moves": moves})


class MintTests(unittest.TestCase):
    def test_coin_subsets_and_first_lock(self):
        count = 0
        for cap in range(1, 11):
            for size in range(cap):
                for subset in combinations(range(2, cap + 1), size):
                    board = Board(cap)
                    for n in subset:
                        if n in board.gaps():
                            board.play(n)
                    self.assertEqual(set(board.gaps()), legal_oracle(cap, subset))
                    for total in range(1, cap + 1):
                        if board.parent[total]:
                            coins = board.coins(total)
                            turn = board.parent[total][1]
                            self.assertEqual(sum(coins), total)
                            self.assertLessEqual(set(coins), set(board.moves[:turn]))
                            self.assertIn(total, legal_oracle(cap, board.moves[:turn-1]))
                    count += 1
        print("Coin subsets checked:", count)

    def test_all_histories_through_ten(self):
        nodes = 0
        terminal = 0
        checked = {}
        def walk(cap, moves):
            nonlocal nodes, terminal
            board = position(cap, moves)
            gaps = legal_oracle(cap, moves)
            self.assertEqual(set(board.gaps()), gaps)
            poison = position(cap, moves + [1])
            self.assertTrue(poison.finished)
            self.assertIn(f"玩家 {board.player} 选了 1", describe(poison))
            terminal += 1
            successors = [walk(cap, moves + [n]) for n in sorted(gaps - {1})]
            outcome = "W" if "L" in successors else "L"
            key = (cap, tuple(sorted(gaps)))
            if key not in checked:
                checked[key] = check_proof(make_proof(board))[0]
            self.assertEqual(outcome, checked[key])
            nodes += 1
            return outcome
        for cap in range(1, 11):
            walk(cap, [])
        print("Histories checked:", nodes, "poison endings:", terminal, "distinct positions:", len(checked))

    def test_rules_and_reference(self):
        self.assertEqual(position(35, [4, 5]).gaps(), [1, 2, 3, 6, 7, 11])
        board = position(12, [4, 5])
        self.assertEqual(board.coins(12), [4, 4, 4])
        self.assertEqual(board.coins(9), [4, 5])
        self.assertIn("第 2 手", board.explain(9))
        for cap, moves in ((1, [1, 2]), (4, [2, 4]), (9, [True]), (0, []), (513, [])):
            with self.assertRaises(ValueError):
                position(cap, moves)
        with self.assertRaises(ValueError):
            make_proof(Board(13))

    def test_poison_and_proof_tampering(self):
        proof = make_proof(Board(1))
        self.assertEqual(check_proof(proof), ("L", 1))
        for edges in ([], [{"move": 1, "poison": 1}], [{"move": 1, "poison": False}]):
            forged = copy.deepcopy(proof)
            forged["tree"]["edges"] = edges
            with self.assertRaises(ValueError):
                check_proof(forged)
        proof = make_proof(position(12, [4, 5]))
        proof["tree"]["edges"][0]["next"]["edges"].pop()
        with self.assertRaises(ValueError):
            check_proof(proof)


if __name__ == "__main__":
    unittest.main()
