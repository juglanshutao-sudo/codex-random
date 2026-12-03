"""Compare every change on all three-event directed graphs with a closure oracle."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import edit


def closure(names, edges):
    reached = set(edges)
    for k in names:
        reached.update((a, b) for a in names for b in names if (a, k) in reached and (k, b) in reached)
    return reached


class EditDeltaTests(unittest.TestCase):
    def test_all_three_vertex_edits(self):
        names = list("ABC")
        pairs = list(itertools.product(names, repeat=2))
        for mask in range(1 << len(pairs)):
            edges = {p for i, p in enumerate(pairs) if mask & (1 << i)}
            model = {"events": names, "edges": [list(p) for p in sorted(edges)]}
            before = closure(names, edges)
            for pair in pairs:
                action = "remove" if pair in edges else "add"
                after = closure(names, edges ^ {pair})
                _, report = edit(model, action, *pair)
                self.assertEqual(report["reachability_added"], sorted(after - before), (mask, pair))
                self.assertEqual(report["reachability_removed"], sorted(before - after), (mask, pair))
