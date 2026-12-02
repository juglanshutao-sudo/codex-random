import math
import unittest
from collections import defaultdict
from fractions import Fraction as F

from model import Graph, Walk, fixtures, harmonic
from turnstile import CHIPS, MOVES, checkpoints, summarize


class HarmonicTests(unittest.TestCase):
    def test_small_drift_example_from_snell(self):
        # Figure 1, The Engel algorithm for absorbing Markov chains.
        g = Graph("drift", "1", {"1": ("L", "2", "2"), "2": ("1", "R", "R")})
        self.assertEqual(harmonic(g), {"L": 0, "R": 1, "1": F(4, 7), "2": F(6, 7)})

    def test_path_gamblers_ruin(self):
        h = harmonic(fixtures()["path"])
        for i in range(1, 9):
            self.assertEqual(h[f"0,{i}"], F(i, 9))

    def test_gate_and_both_words(self):
        for name in ("gate", "clustered", "alternating"):
            g = fixtures()[name]
            self.assertEqual(harmonic(g)[g.source], F(1, 2))

    def test_closed_class_unknown_target_empty_arcs(self):
        for row in (("S",), ("missing",), ()):
            with self.subTest(row=row), self.assertRaises(ValueError):
                harmonic(Graph("bad", "S", {"S": row}))


class WalkTests(unittest.TestCase):
    def test_block_word_all_offsets_against_modular_count(self):
        g = fixtures()["clustered"]
        for k in range(64):
            for r in checkpoints(g, "rotor-offset", k):
                self.assertEqual(r["right"], sum((k+i) % 64 >= 32 for i in range(r["chips"])))
                self.assertEqual(r["steps"], r["chips"])

    def test_gate_and_reinjection(self):
        w = Walk(fixtures()["gate"], "rotor-zero", 0)
        self.assertEqual([w.step() for _ in range(64)], ["G"] * 64)
        self.assertEqual(w.chips, 0)
        self.assertEqual(w.step(), "R")
        self.assertEqual(w.step(), "L")
        self.assertEqual((w.chips, w.right, w.at, w.cursor), (2, 1, "S", {"S": 0, "G": 0}))

    def test_seeded_replay_and_fixed_edges(self):
        g = fixtures()["grid"]
        for method in ("random", "rotor-phase"):
            rows = list(checkpoints(g, method, 7))
            self.assertEqual(rows, list(checkpoints(g, method, 7)))
            self.assertEqual(sorted(r["steps"] for r in rows if r["unit"] == "moves"), list(MOVES))
            self.assertEqual(sorted(r["chips"] for r in rows if r["unit"] == "chips"), list(CHIPS))
            self.assertTrue(all(0 <= r["right"] <= r["chips"] <= r["steps"] for r in rows))

    def test_gradient_and_censoring_summary(self):
        groups = defaultdict(list)
        groups["case", "random", "moves", 4] = [
            dict(chips=0, right=0, steps=4), dict(chips=2, right=2, steps=4)]
        r, = summarize(groups, {"case": F(1, 4)})
        self.assertEqual((r["undefined"], r["rmse"], r["bias"], r["mean_chips"]), (1, .75, .75, 1))
        self.assertIsNone(r["iid_rmse"])
        groups.clear()
        groups["case", "random", "chips", 2] = [dict(chips=2, right=1, steps=4)]
        r, = summarize(groups, {"case": F(1, 4)})
        self.assertAlmostEqual(r["iid_rmse"], math.sqrt(3/32))

    def test_invalid_offset(self):
        for graph, key in (("grid", 0), ("clustered", -1), ("alternating", 64)):
            with self.assertRaises(ValueError):
                Walk(fixtures()[graph], "rotor-offset", key)


if __name__ == "__main__":
    unittest.main()
