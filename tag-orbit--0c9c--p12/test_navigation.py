import unittest
from orbit import run
from tag import Cursor


class BoundaryLabels(unittest.TestCase):
    def test_last_rows_explain_each_outcome(self):
        cases = [
            ("1", [""], 2, 2, "[halt: empty queue]"),
            ("1", ["1"], 2, 2, "[repeat: same state as t=0]"),
            ("11", [""], 1, 2, "[step_limit: 1/1 steps used; unknown]"),
            ("1", ["11"], 7, 2, "[cell_limit: next queue needs 3 bits, cap 2; unknown]"),
        ]
        for initial, program, steps, cells, label in cases:
            with self.subTest(label=label):
                c = Cursor(run({"initial": initial, "program": program}, steps, cells))
                c.go(c.end)
                self.assertIn(label, c.row())
                self.assertNotIn(" append=", c.row())


class ReverseWalk(unittest.TestCase):
    def test_undo_redo_across_byte_boundaries_and_mixed_rules(self):
        import random
        from orbit import step
        rng = random.Random(1171)
        for rules in (["110", "0", "", "1111"], ["11", "10"], ["", "10", "11"]):
            seed = "1101001011110011" * 8
            c = Cursor(run({"initial": seed, "program": rules}, 120, 600))
            states = [(0, seed)]
            for _ in range(c.end):
                states.append(step(rules, states[-1]))
            for moment in [c.end, 0] + [rng.randrange(c.end+1) for _ in range(60)]:
                c.go(moment)
                phase, data = states[moment]
                self.assertIn(f"pc={phase} ", c.row())
                self.assertEqual(c.bits(0, 256), data[:256])
                self.assertEqual(c.bits(35, 17), data[35:52])
                self.assertEqual(c.bits(max(0,len(data)-8), 17), data[-8:])

    def test_long_words_distinguishable(self):
        seed = "0"*39+"101"+"0"*38
        c = Cursor(run({"initial":seed, "program":[""]},20,100))
        self.assertEqual(c.bits(35,10),"0000101000")
        with self.assertRaises(ValueError):
            c.bits(-1, 8)
        with self.assertRaises(ValueError):
            c.bits(0, 257)
