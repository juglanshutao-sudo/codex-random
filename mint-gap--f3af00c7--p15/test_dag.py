import unittest
from mint import Board, check_proof, make_proof, trace


class SharedProofTests(unittest.TestCase):
    def test_all_unique_positions_through_ten(self):
        for cap in range(1, 11):
            seen = set()
            pending = [Board(cap)]
            while pending:
                board = pending.pop()
                gaps = tuple(board.gaps())
                if gaps in seen:
                    continue
                seen.add(gaps)
                tree = make_proof(board)
                dag = make_proof(board, "dag")
                tw, tn = check_proof(tree)
                dw, dn = check_proof(dag)
                self.assertEqual(tw, dw)
                self.assertLessEqual(dn, tn)
                for n in gaps[1:]:
                    child = Board(cap)
                    for m in board.moves + [n]:
                        child.play(m)
                    pending.append(child)

    def test_missing_defence_root_swaps_cycle_and_orphan(self):
        def graph():
            return make_proof(Board(12), "dag")
        d = graph()
        lose = d["nodes"][d["nodes"][d["root"]]["edges"][0]["to"]]
        lose["edges"].pop()
        with self.assertRaisesRegex(ValueError, "覆盖"):
            check_proof(d)
        for patch in ("cycle", "wrong root", "orphan"):
            with self.subTest(patch=patch):
                d = graph()
                if patch == "cycle":
                    d["nodes"][d["root"]]["edges"][0]["to"] = d["root"]
                elif patch == "wrong root":
                    d["root"] = "0x0"
                else:
                    d["nodes"]["0x0"] = {}
                with self.assertRaises(ValueError):
                    check_proof(d)

    def test_trace_both_defences_and_illegal_reply(self):
        board = Board(12)
        board.play(4)
        board.play(5)
        for encoding in ("tree", "dag"):
            d = make_proof(board, encoding)
            for defence, response in [(6, 7), (7, 6)]:
                lines = trace(d, [defence, 3, 1])
                self.assertIn(f"玩家 1 选 {response}", lines)
                self.assertIn("玩家 1 胜", lines)
            self.assertIn("玩家 1 胜", trace(d, [1]))
            for bad in ([8], [1, 3]):
                with self.assertRaises(ValueError):
                    trace(d, bad)
