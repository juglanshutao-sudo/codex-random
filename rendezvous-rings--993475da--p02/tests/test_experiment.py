import unittest
from fractions import Fraction
from itertools import permutations
from unittest.mock import patch

from experiment import Placement, evaluate, weights_for


class PlacementTests(unittest.TestCase):
    def test_reordering_and_monotonicity(self):
        for method, v in [("ring", 4), ("hrw", 0)]:
            old = Placement(method, (3, 1, 2), v, 5)
            larger = Placement(method, (1, 2, 3, 4), v, 5)
            same = Placement(method, (2, 3, 1), v, 5)
            for k in range(500):
                self.assertEqual(old.owner(k), same.owner(k))
                self.assertIn(larger.owner(k), (4, old.owner(k)))

    def test_ties_stable_under_membership_permutation(self):
        with patch("experiment.digest", return_value=17):
            for members in permutations((2, 1, 3)):
                for method, v in [("ring", 2), ("hrw", 0)]:
                    self.assertEqual(Placement(method, members, v, 1).owner(99), 1)

    def test_single_node_and_invalid_members(self):
        for method, v in [("ring", 2), ("modulo", 0), ("hrw", 0)]:
            self.assertEqual(Placement(method, [42], v, 10).owner(3), 42)
            for invalid in [[], [1, 1]]:
                with self.assertRaises(ValueError):
                    Placement(method, invalid, v, 10)

    def test_sparse_denominator_and_weighted_movement(self):
        old, new = [0, 1, 1], [2, 1, 1]
        weights = weights_for(3, Fraction(3, 5))
        metrics, loads = evaluate(new, old, [0, 1, 2, 3], {0, 1}, weights)
        self.assertEqual([row[0] for row in loads], [0, 2, 1, 0])
        self.assertEqual(metrics["moved_keys"], 1)
        self.assertEqual(metrics["survivor_moves"], 0)
        self.assertEqual(metrics["moved_units"] / metrics["total_units"], 0.6)
        self.assertAlmostEqual(metrics["demand_peak"], 2.4)

    def test_wrap_and_collision_against_linear_oracle(self):
        from experiment import digest as real_digest
        ring = Placement("ring", (0, 1, 4), 3, 13)
        points = [0, 2**64-1, *(p for p, _ in ring.tokens)]
        for point in points:
            expected = min(ring.tokens, key=lambda entry: ((entry[0] - point) % 2**64, entry[1]))[1]
            with patch("experiment.digest", return_value=point):
                self.assertEqual(ring.owner(79), expected)
        self.assertNotEqual(real_digest(b"K", 2, 1), real_digest(b"T", 2, 1))

    def test_control_replay_and_invalid_config(self):
        from experiment import replay, validate
        cfg = {"seeds": [11], "virtual_nodes": [8], "cases": [
            {"name": "x", "keys": 128, "nodes": 5, "hot_share": "3/4"}]}
        rows, nodes = replay(cfg)
        self.assertEqual(replay(cfg), (rows, nodes))
        for r in rows:
            selected = [n for n in nodes if all(n[key] == r[key] for key in ("seed", "method", "vnodes", "event"))]
            self.assertEqual(sum(n["keys"] for n in selected), 128)
            self.assertEqual(sum(n["units"] for n in selected), r["total_units"])
            self.assertEqual(sum(n["hot_owner"] for n in selected), 1)
            if r["event"] != "base":
                self.assertEqual(r["survivor_moves"] == 0, r["method"] != "modulo")
        for invalid in (dict(cfg, seeds=[True]), dict(cfg, virtual_nodes=[0]),
                        dict(cfg, cases=[dict(cfg["cases"][0], hot_share="2")])):
            with self.assertRaises(ValueError):
                validate(invalid)
