from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from witness import audit


def fixture(name):
    return (ROOT / "examples" / (name + ".pgn")).read_text(encoding="utf-8")


class CandidateTests(unittest.TestCase):
    def test_lindores_black_prospect(self):
        src = fixture("lindores-window")
        both = audit(src, 9, "Rb5", True)
        survey = both.pop("candidates")
        choice = both.pop("intended")
        self.assertEqual(both, audit(src, 9))
        self.assertEqual(survey["claimant"], "黑")
        self.assertEqual(survey["legal_moves_checked"], 18)
        self.assertEqual(survey["matches"], [choice])
        self.assertEqual([w["game_ply"] for w in choice["prior_witnesses"]], [66, 72])
        self.assertEqual(choice["hypothetical"]["game_ply"], 76)

    def test_two_qualifying_moves(self):
        report = audit(fixture("two-claims"), candidates=True)
        self.assertEqual(report["current"]["status"], "threefold")
        self.assertEqual(report["candidates"]["legal_moves_checked"], 20)
        votes = {opt["move"]: [w["ply"] for w in opt["prior_witnesses"]]
                 for opt in report["candidates"]["matches"]}
        self.assertEqual(votes, {"9.Nc3": [5, 13], "9.Nf3": [1, 9]})

    def test_no_previous_positions(self):
        for src in ["*", '[FEN "4k3/8/8/8/8/8/8/R3K2R w KQ - 0 34"]\n*']:
            with self.subTest(src=src):
                report = audit(src, candidates=True)
                self.assertGreater(report["candidates"]["legal_moves_checked"], 0)
                self.assertEqual(report["candidates"]["matches"], [])

    def test_fifth_is_still_hypothetical(self):
        src = fixture("knight-cycle")
        before = audit(src, at=15, candidates=True)
        self.assertEqual(before["current"]["status"], "threefold")
        [option] = before["candidates"]["matches"]
        self.assertEqual(option["count_if_played"], 5)
        self.assertEqual([w["ply"] for w in option["prior_witnesses"]], [0, 4, 8, 12])
        self.assertEqual(option["hypothetical"]["ply"], 16)
        terminal = audit(src, candidates=True)["candidates"]
        self.assertEqual(terminal["terminal_reason"], "五次重复")
        self.assertEqual(terminal["matches"], [])
        self.assertEqual(terminal["legal_moves_checked"], 0)

    def test_stalemate(self):
        report = audit('[FEN "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"]\n*', candidates=True)
        self.assertEqual(report["candidates"]["terminal_reason"], "逼和")
        self.assertEqual(report["candidates"]["legal_moves_checked"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
