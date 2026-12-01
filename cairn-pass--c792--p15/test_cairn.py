import json
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from journal import Journal
from kalah import END, NORTH, SOUTH, STARTS, Position, choose, evaluate, initial, legal, sow
from play import result

ROOT = Path(__file__).resolve().parent


def reference(state, pit):
    """Two banks seen from the mover, distributive quotient/remainder sow."""
    b, actor = state
    banks = [list(b[:7]), list(b[7:])]
    active, away = banks[actor], banks[1 - actor]
    seeds, active[pit - 1] = active[pit - 1], 0
    lane = active + away[:6]
    laps, tail = divmod(seeds, 13)
    for i in range(13):
        distance = (i - (pit - 1) - 1) % 13
        lane[i] += laps + int(distance < tail)
    end = (pit - 1 + seeds) % 13
    captured = 0
    if end < 6 and lane[end] == 1:
        across = 7 + (5 - end)
        if lane[across]:
            captured = 1 + lane[across]
            lane[6] += captured
            lane[end] = lane[across] = 0
    active[:] = lane[:7]
    away[:6] = lane[7:]
    next_actor = actor if end == 6 else 1 - actor
    if min(sum(bank[:6]) for bank in banks) == 0:
        next_actor = END
        for bank in banks:
            bank[:] = [0] * 6 + [sum(bank)]
    return Position(tuple(banks[0] + banks[1]), next_actor), captured


class Rules(unittest.TestCase):
    def test_published_bonus_and_capture(self):
        event = sow(initial(), 3)
        self.assertEqual(event.after, Position((4,4,0,5,5,5,1,4,4,4,4,4,4,0), SOUTH))
        b = (1,0,2,2,2,2,0,1,1,1,1,4,1,0)
        event = sow(Position(b, SOUTH), 1)
        self.assertEqual(event.captured, 5)
        self.assertEqual(event.after, Position((0,0,2,2,2,2,5,1,1,1,1,0,1,0), NORTH))

    def test_terminal_suppresses_bonus_and_draw(self):
        event = sow(Position((0,0,0,0,0,1,1,2,0,0,0,0,0,0), SOUTH), 6)
        self.assertEqual((event.after.side, event.swept, legal(event.after)), (END, (0,2), ()))
        self.assertEqual(result(event.after), "Draw. South 2, North 2.")
        with self.assertRaises(ValueError):
            sow(event.after, 1)

    def test_empty_opposite_and_own_restart(self):
        state = Position((1,0,2,0,0,0,0,1,0,0,0,0,0,0), SOUTH)
        self.assertEqual(sow(state,1).captured, 0)
        state = Position((13,1,1,1,1,1,0,1,1,1,1,1,2,5), SOUTH)
        event = sow(state,1)
        self.assertEqual((event.last, event.captured, event.after.board[13]), (0,4,5))
        with self.assertRaises(ValueError):
            sow(event.after, 6)

    def test_differential_complete_games(self):
        rng = random.Random(20261201)
        seen = Counter()
        for game in range(240):
            state = initial(tuple(STARTS)[game % 3], game % 2)
            total = sum(state.board)
            for _ in range(400):
                if state.side == END:
                    break
                pit = rng.choice(legal(state))
                event = sow(state, pit)
                oracle, captured = reference(state, pit)
                self.assertEqual((event.after, event.captured), (oracle, captured))
                self.assertEqual(sum(event.after.board), total)
                seen["capture"] += bool(captured)
                seen["bonus"] += state.side == event.after.side
                seen["sow"] += 1
                state = event.after
            self.assertEqual(state.side, END)
            self.assertEqual(state.board[6]+state.board[13], total)
        self.assertGreater(seen["sow"], 7000)
        self.assertGreater(min(seen["capture"], seen["bonus"]), 500)


class Search(unittest.TestCase):
    def test_alpha_beta_matches_exhaustive_search(self):
        def oracle(node, depth):
            if not depth or node.side == END:
                return evaluate(node)
            values = [oracle(reference(node,p)[0], depth-1) for p in legal(node)]
            return (max if node.side == SOUTH else min)(values)
        rng = random.Random(428)
        for first in (NORTH, SOUTH):
            state = initial("short", first)
            for _ in range(9):
                guess = choose(state, 4)
                exact = oracle(state, 4)
                self.assertEqual(guess.value, exact)
                self.assertEqual(oracle(reference(state,guess.pit)[0],3), exact)
                state = reference(state,rng.choice(legal(state)))[0]

    def test_bonus_chain_solver_both_seats(self):
        # Two seeds reach both the store and a second move, then a 3-seed sweep.
        b = (0,0,0,0,1,1,18,0,0,0,0,0,3,18)
        for side, board in [(SOUTH,b),(NORTH,b[7:]+b[:7])]:
            state = Position(board, side)
            best = choose(state, 8)
            self.assertEqual(best.pit, 6)
            self.assertEqual(reference(state,best.pit)[0].side, side)


class Persistence(unittest.TestCase):
    def test_rewind_ai_and_fork(self):
        game = Journal()
        game.play(1)
        game.play(3)
        self.assertEqual(game.current.side, NORTH)
        game.play(1)
        self.assertEqual(game.current.side, SOUTH)
        gfinal = game.current
        game.undo()
        self.assertEqual(game.cursor, 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"a saved game.json"
            game.save(path)
            copied = Journal.load(path)
            self.assertEqual(copied.current, initial())
            copied.redo()
            self.assertEqual(copied.current, gfinal)
            copied.undo()
            copied.play(3)
            self.assertEqual(len(copied.events), 1)
            with self.assertRaises(ValueError):
                copied.redo()

    def test_create_only_and_explicit_update(self):
        with tempfile.TemporaryDirectory() as folder:
            notes = Path(folder) / "notebook.txt"
            notes.write_text("field notes")
            game = Journal()
            with self.assertRaises(ValueError):
                game.save(notes)
            with self.assertRaises(ValueError):
                game.save(notes, replace_game=True)
            self.assertEqual(notes.read_text(), "field notes")
            record = Path(folder) / "match.json"
            game.save(record)
            game.play(3)
            with self.assertRaises(ValueError):
                game.save(record)
            self.assertEqual(Journal.load(record).cursor, 0)
            game.save(record, replace_game=True)
            self.assertEqual(Journal.load(record).current, game.current)

    def test_corrupt_journal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"game.json"
            Journal().save(path)
            valid = json.loads(path.read_text())
            for change in ({"format":"future"}, {"moves":[True]}, {"moves":[7]},
                           {"moves":[3,3]}, {"cursor":True}, {"cursor":4}, {"seat":[]}, {"moves":"3"}):
                path.write_text(json.dumps(dict(valid, **change)))
                with self.assertRaises(ValueError):
                    Journal.load(path)

    def test_entrypoint_save_resume_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"match file.json"
            def run(*args, commands=""):
                return subprocess.run([sys.executable,"-B",str(ROOT/"play.py"),*args],
                                      input=commands,text=True,capture_output=True)
            a = run("--seat","both","--linear",commands=f"preview 3\n3\npreview 1\nundo\nsave {path}\nquit\n")
            self.assertIn("Saved 0/1", a.stdout)
            self.assertIn("Preview: South 1 lands in South 5. North would sow next.", a.stdout)
            b = run("--load",str(path),commands="redo\nhistory\nquit\n")
            self.assertIn("Move 1 of 1", b.stdout)
            c = run("--replay",str(path),"--at","1")
            self.assertIn("South plays again",c.stdout)
            self.assertEqual((a.returncode,b.returncode,c.returncode),(0,0,0))
            self.assertEqual(run("--replay",str(path),"--at","2").returncode,2)


if __name__ == "__main__":
    unittest.main()
