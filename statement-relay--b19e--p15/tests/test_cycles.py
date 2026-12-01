"""All 512 digraphs on three IDs, including self-loops, compared with reachability."""
import itertools
import unittest
from ledger import cycle_groups


class CycleOracle(unittest.TestCase):
    def test_every_three_node_graph_against_repeated_reachability(self):
        keys = ("a", "b", "c")
        edges = list(itertools.product(keys, repeat=2))
        for mask in range(1 << len(edges)):
            children = {k: set() for k in keys}
            parents = {k: set() for k in keys}
            for i, (left, right) in enumerate(edges):
                if mask & (1 << i):
                    children[left].add(right)
                    parents[right].add(left)
            reach = {k: set(children[k]) for k in keys}
            for _ in keys:
                reach = {k: targets.union(*(children[t] for t in targets)) for k, targets in reach.items()}
            expected = {tuple(k for k in keys if k in reach[root] and root in reach[k])
                        for root in keys if root in reach[root]}
            self.assertEqual({tuple(g) for g in cycle_groups(set(keys), children, parents)},
                             expected, f"directed edge mask {mask}")
