import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor" / "chess-1.11.2.zip"))
import chess
import chess.pgn


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "variation_press.py"), *map(str, args)],
                          capture_output=True, text=True)


class VariationPressTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "source.pgn"
        self.out = self.folder / "lesson"
        self.source.write_bytes((ROOT / "examples" / "lesson.pgn").read_bytes())

    def build(self):
        p = cli("build", self.source, self.out)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads((self.out / "index.json").read_text())

    def test_asterisk_terminates_a_move_without_whitespace(self):
        self.source.write_text("1.e4 e5*")
        self.build()
        self.assertEqual(cli("verify", self.source, self.out).returncode, 0)

    def test_replay_every_card_against_the_original_tree(self):
        idx = self.build()
        self.assertEqual(len(idx["cards"]), 9)
        self.assertEqual(idx["source_sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        originals = []
        with self.source.open() as f:
            while (game := chess.pgn.read_game(f)) is not None:
                self.assertFalse(game.errors)
                originals.append(game)
        for card in idx["cards"]:
            original = originals[card["game"] - 1]
            node = original
            for step in card["child_path"]:
                node = node.variation(step)
            question = chess.pgn.read_game(io.StringIO((self.out / card["question"]).read_text()))
            answer = chess.pgn.read_game(io.StringIO((self.out / card["answer"]).read_text()))
            self.assertFalse(question.errors or answer.errors)
            self.assertFalse(question.variations or question.comment)
            self.assertNotIn("Source", question.headers)
            self.assertEqual(question.headers["FEN"], node.parent.board().fen(en_passant="fen"))
            self.assertEqual(answer.headers["FEN"], question.headers["FEN"])
            self.assertEqual(list(answer.mainline_moves()), [node.move, *node.mainline_moves()])
            self.assertEqual(answer.end().board().fen(en_passant="fen"), node.end().board().fen(en_passant="fen"))
        inner = next(c for c in idx["cards"] if c["game"] == 1 and c["child_path"] == [0, 1, 0, 1])
        self.assertEqual(inner["prefix_san"], ["e4", "c5", "Nf3"])
        self.assertEqual(inner["line_san"], ["Nc6", "Bb5"])
        self.assertIn("Pin the knight.", (self.out / inner["answer"]).read_text())
        self.assertIn("$1", (self.out / inner["answer"]).read_text())

    def test_rejects_incomplete_or_corrupt_input_atomically(self):
        for fragment in ["1. e4 wrong e5 *", "1. e4 e5 (1... Bh3) *", "1. e4 e5 (1... c5 *",
                         "1. e4 () *", "1. e4 {truncated", "1. e4 e5", "1. e4 9... c5 *",
                         '[SetUp "1"]\n\n1. e4 *', '[Result "1-0"]\n\n1. e4 *']:
            with self.subTest(fragment=fragment):
                self.source.write_text("1. d4 d5 *\n\n" + fragment)
                p = cli("build", self.source, self.out)
                self.assertNotEqual(p.returncode, 0)
                self.assertFalse(self.out.exists())
                self.assertRegex(p.stderr, r"line \d+, column \d+")

    def test_clobber_protection_and_verify_tamper(self):
        idx = self.build()
        self.assertEqual(cli("verify", self.source, self.out).returncode, 0)
        page = self.out / idx["cards"][0]["answer"]
        page.write_text("replaced")
        self.assertNotEqual(cli("build", self.source, self.out).returncode, 0)
        self.assertEqual(page.read_text(), "replaced")
        self.assertNotEqual(cli("verify", self.source, self.out).returncode, 0)

    def test_strict_fen_keeps_noncapturable_target_on_setup(self):
        fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
        self.source.write_text(f'[SetUp "1"]\n[FEN "{fen}"]\n\n1... c5 *')
        card = self.build()["cards"][0]
        self.assertEqual(card["start_fen"], fen)

    def test_trace_reports_location_choices_and_detects_stale_source(self):
        idx = self.build()
        card = next(c for c in idx["cards"] if c["line_san"] == ["Nc6", "Bb5"])
        result = cli("trace", self.source, self.out, card["id"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("path 0/1/0/1", result.stdout)
        self.assertIn("d6 | Nc6", result.stdout)
        self.assertIn("Pin the knight.", result.stdout)
        self.source.write_text(self.source.read_text().replace("Club room", "New venue"))
        self.assertNotEqual(cli("trace", self.source, self.out, card["id"]).returncode, 0)

    def test_semicolon_comment_and_distinct_transposition_paths(self):
        self.source.write_text('1. Nf3 (1. g3 d5 2. Nf3) d5 2. g3 ;same position\n*')
        cards = self.build()["cards"]
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["end_fen"].split()[:4], cards[1]["end_fen"].split()[:4])
        self.assertNotEqual(cards[0]["child_path"], cards[1]["child_path"])
        self.assertIn("same position", (self.out / cards[0]["answer"]).read_text())


if __name__ == "__main__":
    unittest.main()
