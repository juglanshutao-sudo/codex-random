"""A second Kalah implementation checks complete endgame results and lines."""
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path
import random
import subprocess
import sys
import unittest

from endgame import MAX_LIVE, analyze, report
from journal import Journal
from kalah import END, NORTH, SOUTH, Position, initial
from test_cairn import reference


@lru_cache(maxsize=None)
def final_margin(state):
    if state.side == END:
        return state.board[6] - state.board[13]
    candidates = independent_pits(state)
    values = [final_margin(reference(state, pit)[0]) for pit in candidates]
    return (max if state.side == SOUTH else min)(values)


def independent_pits(state):
    bank = state.board[:6] if state.side == SOUTH else state.board[7:13]
    return tuple(i for i, count in enumerate(bank, 1) if count)


class ExactEndgame(unittest.TestCase):
    def check_position(self, state):
        outcome = analyze(state)
        expected = {p: final_margin(reference(state, p)[0]) for p in independent_pits(state)}
        self.assertEqual({line.pit: line.scores[0]-line.scores[1] for line in outcome.lines}, expected)
        actual = [line.scores[state.side] for line in outcome.lines]
        self.assertEqual(actual, sorted(actual, reverse=True))
        for line in outcome.lines:
            node = state
            for index, (actor, pit) in enumerate(line.moves):
                self.assertEqual(node.side, actor)
                self.assertIn(pit, independent_pits(node))
                if index == 0:
                    self.assertEqual(pit, line.pit)
                child = reference(node, pit)[0]
                if index:
                    self.assertEqual(final_margin(node), final_margin(child))
                node = child
            self.assertEqual(node.side, END)
            self.assertEqual(line.scores, (node.board[6],node.board[13]))

    def test_every_legal_two_three_four_live_seed_distribution(self):
        positions = 0
        for total in (2,3,4):
            for layout in combinations_with_replacement(range(12), total):
                if layout[0] >= 6 or layout[-1] < 6:
                    continue
                pits = tuple(layout.count(i) for i in range(12))
                for side in (SOUTH, NORTH):
                    self.check_position(Position(pits[:6] + (7,) + pits[6:] + (11,), side))
                    positions += 1
        self.assertEqual(positions, 72 + 504 + 2226)

    def test_larger_endgames_both_seats_and_tied_optima(self):
        rng = random.Random(145693)
        for total in range(5, MAX_LIVE + 1):
            for _ in range(6):
                layout = [rng.randrange(6), rng.randrange(6, 12)]
                layout.extend(rng.randrange(12) for _ in range(total - 2))
                pits = tuple(layout.count(i) for i in range(12))
                for side in (SOUTH, NORTH):
                    self.check_position(Position(pits[:6] + (10,) + pits[6:] + (11,), side))
        state = Position((1,1,0,0,0,0,0,0,1,0,0,0,0,0), SOUTH)
        self.assertIn("Pit 1 *:", report(state))
        self.assertIn("Pit 2 *:", report(state))

    def test_public_analysis_entrypoints(self):
        root = Path(__file__).parent
        path = str(root / "evidence/endgame.json")
        def run(options, commands=""):
            return subprocess.run([sys.executable, "-B", str(root/"play.py"), *options],
                                  input=commands, capture_output=True, text=True)
        exact = run(["--endgame", path, "--at", "20", "--linear"])
        self.assertEqual(exact.returncode, 0)
        self.assertIn("Pit 3: win by 2", exact.stdout)
        self.assertIn("North store 13", exact.stdout)
        early = run(["--endgame", path, "--at", "0"])
        self.assertEqual(early.returncode, 2)
        self.assertIn("36 seeds remain", early.stderr)
        interactive = run(["--load", path], "study\n5\nundo\nstudy\nquit\n")
        self.assertEqual(interactive.returncode, 0)
        self.assertEqual(interactive.stdout.count("Pit 5 *: win by 4"), 2)
        self.assertIn("Move 20 of 21", interactive.stdout)

    def test_ceiling_replay_has_wins_and_a_loss(self):
        game = Journal.load(Path(__file__).parent / "evidence/endgame.json")
        state = game.current
        self.assertEqual(sum(state.board)-state.board[6]-state.board[13],MAX_LIVE)
        self.check_position(state)
        self.assertEqual([(line.pit,line.scores) for line in analyze(state).lines],
                         [(5,(16,20)),(3,(17,19)),(6,(20,16))])

    def test_early_and_terminal_positions(self):
        with self.assertRaisesRegex(ValueError, "48 seeds"):
            analyze(initial())
        with self.assertRaisesRegex(ValueError, "9 seeds"):
            analyze(Position((0,1,0,0,0,0,0,0,0,8,0,0,0,0), NORTH))
        with self.assertRaisesRegex(ValueError, "ended"):
            analyze(Position((0,)*6+(24,)+(0,)*6+(24,), END))


if __name__ == "__main__":
    unittest.main()
