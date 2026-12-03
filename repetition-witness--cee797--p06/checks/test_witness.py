import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from witness import audit, key, chess


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.knights = (ROOT / "examples/knight-cycle.pgn").read_text()
        self.lindores = (ROOT / "examples/lindores-window.pgn").read_text()

    def test_observed(self):
        report = audit(self.lindores)
        self.assertEqual(report["current"]["status"], "threefold")
        self.assertEqual([x["game_ply"] for x in report["current"]["witnesses"]], [66, 72, 76])
        self.assertTrue(report["history"]["prior_history_unknown"])

    def test_intended_not_played(self):
        report = audit(self.lindores, 9, "Rb5")
        self.assertEqual(report["current"]["status"], "unproven")
        self.assertEqual(report["events"], [])
        self.assertEqual(report["intended"]["claimant"], "黑")
        self.assertTrue(report["intended"]["qualifies"])
        self.assertEqual([x["ply"] for x in report["intended"]["prior_witnesses"]], [0, 6])
        self.assertEqual(report["intended"]["hypothetical"]["ply"], 10)
        self.assertFalse(audit(self.knights, 0, "e4")["intended"]["qualifies"])

    def test_zero_and_five(self):
        report = audit(self.knights)
        self.assertEqual(report["current"]["status"], "fivefold")
        self.assertEqual([x["ply"] for x in report["current"]["witnesses"]], [0, 4, 8, 12, 16])
        self.assertFalse(report["history"]["prior_history_unknown"])
        with self.assertRaisesRegex(ValueError, "终局"):
            audit(self.knights, intended="Nf3")

    def test_annotated_mainline(self):
        src = '1.Nf3!? {hidden Nf6} (1.e4 c5 (1...d5)) Nf6 $1 ; ignore d4\n2.Ng1 Ng8 *'
        self.assertEqual([x["ply"] for x in audit(src)["current"]["witnesses"]], [0, 4])

    def test_castling_rights(self):
        src = '[FEN "4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1"]\n1.Rh2 Kf8 2.Rh1 Ke8 *'
        self.assertEqual(audit(src)["current"]["witnesses"][0]["ply"], 4)

    def test_ep(self):
        for rank8, equal in [("k3r3", True), ("k7", False)]:
            board = chess.Board(f"{rank8}/8/8/3pP3/8/8/8/4K3 w - d6 0 2")
            before = key(board)
            board.ep_square = None
            self.assertEqual(before == key(board), equal)

    def test_bad_input(self):
        for src in ["", "1.e4 nonsense *", "1.e5 *", "1.-- *", "1.e4 (1.d4 *",
                    '[Variant "Chess960"]\n*', '[SetUp "1"]\n*', "1.e4 * d5",
                    '[FEN "8/8/8/8/8/8/8/8 w - - 0 1"]\n*']:
            with self.subTest(src=src), self.assertRaises(ValueError):
                audit(src)
        with self.assertRaises(ValueError):
            audit(self.knights, -1)

    def test_earlier_terminal(self):
        with self.assertRaisesRegex(ValueError, "终局"):
            audit(self.knights.replace("Ng8 1/2-1/2", "Ng8 9.Nf3 1/2-1/2"))
        src = "1. f3 e5 2. g4 Qh4# 0-1"
        self.assertEqual(audit(src)["current"]["ending"], "将死")


if __name__ == "__main__":
    unittest.main(verbosity=2)
