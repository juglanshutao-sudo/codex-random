import tempfile
import unittest
from pathlib import Path

from exchange import END, Shift, load, policy, save


class ExchangeTests(unittest.TestCase):
    def test_completions_and_relay_at_same_minute(self):
        game = Shift("ferry", 7)
        game.step("1/A")
        self.assertFalse(game.available(game.calls["6"]))
        game.step("wait")
        game.step("wait")
        self.assertIn("1", game.done)
        self.assertTrue(game.available(game.calls["6"]))
        self.assertNotIn("A", game.busy)

    def test_invalid_move_is_atomic(self):
        game = Shift("snow", 11)
        before = game.board()
        with self.assertRaises(ValueError):
            game.step("8/B")
        self.assertEqual(game.board(), before)
        self.assertEqual(game.actions, [])

    def test_endings_and_reservations(self):
        for story in ("ferry", "snow"):
            for seed in range(24):
                for strategy in ("deadline", "relay"):
                    game = Shift(story, seed)
                    while game.clock < END:
                        move = policy(game, strategy)
                        if move != "wait":
                            code, line = move.split("/")
                            call = game.calls[code]
                            end = game.clock + dict(call.routes)[line]
                            self.assertNotIn(line, game.busy)
                            self.assertLessEqual(end, call.due)
                            if line == game.test_line:
                                self.assertTrue(end <= game.test_start or game.clock >= game.test_end)
                            if call.parent:
                                self.assertIn(call.parent, game.done)
                        game.step(move)
                    self.assertFalse(game.busy)
                    self.assertIn(str(game.score)+"/22", game.ending())
                    with self.assertRaises(ValueError):
                        game.step("wait")

    def test_save_and_resume(self):
        game = Shift("snow", 5)
        for _ in range(6):
            game.step(policy(game, "relay"))
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"shift.json"
            save(game, dest)
            restored = load(dest)
            self.assertEqual(restored.board(), game.board())
            self.assertEqual(restored.journal, game.journal)
            for _ in range(END - 6):
                move = policy(game, "deadline")
                game.step(move)
                restored.step(move)
            self.assertEqual(restored.ending(), game.ending())


if __name__ == "__main__":
    unittest.main()
