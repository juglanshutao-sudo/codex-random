import itertools
import json
from pathlib import Path
import random
import tempfile
import unittest

import parliament as p


class PaperRules(unittest.TestCase):
    def test_mirror_and_invert_whole_piles(self):
        row = ((1, -2), (3,), (-4, 5), (6, -7), (8,))
        out, seams = p.fold(row, "L2")
        self.assertEqual(out, ((-3,-4,5),(2,-1,6,-7),(8,)))
        self.assertEqual(seams, ((3,-4),(1,6)))
        mirror, _ = p.fold(row[::-1], "R2")
        self.assertEqual(mirror, out[::-1])

    def test_facing_marks_and_blank(self):
        cards = ("OX", "OX", "..", ".X")
        row, seams = p.fold(p.opening(cards), "L2")
        self.assertEqual(p.awards(cards, seams), (0,0))
        self.assertEqual(p.count_layers(cards, row), (0,0))
        cards = ("XO","O.","O.", "XO")
        self.assertEqual(p.awards(cards, seams), (1,1))
        self.assertEqual(p.count_layers(cards, row), (1,1))

    def test_no_actions_after_singleton_and_reject_overhang(self):
        for row, move in [(((1,),), "L1"), (((1,), (2,), (3,)), "R2"),
                          (((1,), (2,)), "L0"), (((1,), (2,)), "Q1")]:
            with self.subTest(move=move):
                with self.assertRaises(ValueError):
                    p.fold(row, move)

    def test_first_moves_match_probe(self):
        game = p.Game(p.LESSONS["swing"][1])
        self.assertEqual(game.options(), {"L1":0,"R1":0,"L2":0,"R2":1,
                                         "L3":1,"R3":-1,"L4":1,"R4":1})

    def test_total_and_optimality_against_independent_physical_tree(self):
        # For right folds the moving column j lands at 2*hinge-1-j, left and right alike.
        def solve(cards, row, circle):
            if len(row)==1:
                faces = [cards[abs(n)-1][::1 if n>0 else -1] for n in row[0]]
                return sum((a[1]=="O")-(a[1]=="X") for a,b in zip(faces,faces[1:]) if a[1]==b[0])
            vals = []
            for hinge in range(1,len(row)):
                for is_left in (True, False):
                    k = hinge if is_left else len(row)-hinge
                    if 2*k>len(row): continue
                    work = list(row)
                    for j in (range(hinge) if is_left else range(hinge,len(row))):
                        target = 2*hinge-1-j
                        work[target] = tuple(-n for n in reversed(row[j])) + row[target]
                    vals.append(solve(cards, work[hinge:] if is_left else work[:hinge], not circle))
            return (max if circle else min)(vals)

        rng = random.Random(103)
        for width in range(2,8):
            for _ in range(4):
                cards = tuple("".join(rng.choices("OX.",k=2)) for _ in range(width))
                game = p.Game(cards)
                while len(game.row)>1:
                    choices = game.options()
                    self.assertEqual((max if game.circle else min)(choices.values()), solve(cards, game.row, game.circle))
                    game.play(rng.choice(list(choices)))
                    self.assertEqual(game.score,p.count_layers(cards,game.row))

    def test_replay_history_checked_and_partial_resumed(self):
        game = p.Game(p.LESSONS["swing"][1])
        game.play("R2")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"sitting.json"
            p.save(game,path)
            restored = p.load(path)
            self.assertEqual(restored.row,game.row)
            self.assertEqual(restored.options(),game.options())
            data = json.loads(path.read_text())
            data["moves"].append("L99")
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                p.load(path)

    def test_terminal_audit_rejects_unfinished_tally_and_prediction(self):
        game=p.Game(("XO","O.","O.","XO"))
        with self.assertRaisesRegex(ValueError,"unfinished"):
            p.terminal_result(game)
        game.play("L2")
        game.play("R1")
        circles,squares=p.terminal_result(game)
        with self.assertRaisesRegex(RuntimeError,"forecast"):
            p.terminal_result(game,circles-squares+1)
        game.score=(circles+1,squares)
        with self.assertRaisesRegex(RuntimeError,"roll call"):
            p.terminal_result(game)
