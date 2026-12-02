import csv
from itertools import product
from pathlib import Path
import tempfile
import unittest

from comparison import order_comparison
from model import augment, check_online


class ComparisonChecks(unittest.TestCase):
    def test_capped_paths_match_minimum_required_changes(self):
        choices = list(product((0, 1), (2, 3)))
        for order in product(choices, repeat=4):
            for cap in (0, 1, 2):
                old = []
                for size in range(1, 5):
                    pairs = order[:size]
                    move_counts = [sum(a != b for a, b in zip(old, assignment))
                                   for assignment in product(*pairs) if len(set(assignment)) == size]
                    got = augment(pairs, max_evictions=cap)
                    self.assertTrue(check_online(pairs, got))
                    can_place = bool(move_counts) and min(move_counts) <= cap
                    self.assertEqual(got["completed"], can_place)
                    if not can_place:
                        self.assertEqual(got["first_failed_key"], size - 1)
                        break
                    self.assertLessEqual(got["max_depth"], cap)
                    old = got["layout"]

    def test_full_graph_unchanged_by_30_orders(self):
        with tempfile.TemporaryDirectory() as path:
            counts = order_comparison(Path(path))
            self.assertEqual([1, 3, 26], [c["orders"] for c in counts])
            with (Path(path) / "orders.csv").open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len({row["local_pairs"] for row in rows}), 30)
            self.assertEqual({row["full_maximum"] for row in rows}, {"4"})
