import itertools
import unittest

from graphs import Graph, family, relabel
from symbolic import eliminate
from oracle import exact


class FillFrontTests(unittest.TestCase):
    def test_tree_fronts(self):
        for h in range(2, 8):
            graph = family("tree", h)
            for method, k in [("natural", 2**h), ("static", 2**(h-1))]:
                result = eliminate(graph, method)
                self.assertEqual((result.fill, result.peak), ((k-1)**2, k+1))
            self.assertEqual(eliminate(graph, "dynamic").fill, 0)
            reverse, _ = relabel(graph, "reverse")
            self.assertEqual(eliminate(reverse, "natural").fill, 0)
            self.assertEqual(eliminate(reverse, "static").fill, 1)

    def test_bridge_counterexample(self):
        graph = family("chain", 2)
        r = eliminate(graph, "dynamic")
        self.assertEqual((r.fill, r.peak), (1, 4))
        result = exact(graph)
        self.assertEqual((result["fill"]["value"], result["peak"]["value"]), (0, 4))
        self.assertEqual(eliminate(graph, result["fill"]["order"]).fill, 0)

    def test_exact_matches_permutations(self):
        for graph in [family("cycle", 5), family("tree", 2), Graph(4, [(0, 1)])]:
            results = [eliminate(graph, order) for order in itertools.permutations(range(graph.n))]
            optimum = exact(graph)
            for field in ("fill", "peak"):
                expected = min(getattr(r, field) for r in results)
                self.assertEqual(optimum[field]["value"], expected)
                self.assertEqual(getattr(eliminate(graph, optimum[field]["order"]), field), expected)

    def test_graph_and_order_errors(self):
        for args in [(2, [(0, 0)]), (3, [(0, 1), (1, 0)]), (1, [(True, 0)]), (2, [(0, 2)])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Graph(*args)
        with self.assertRaises(ValueError):
            eliminate(family("cycle", 3), [0, 0, 2])
        with self.assertRaises(ValueError):
            exact(family("tree", 4))

    def test_empty_and_accounting(self):
        for graph in [Graph(0, []), Graph(1, []), Graph(5, [(1, 2)])]:
            r = eliminate(graph, "dynamic")
            self.assertEqual(sum(1+len(s.neighbors) for s in r.steps), r.nnz)
            self.assertEqual(r.nnz, graph.n + len(graph.edges) + r.fill)
            self.assertEqual(exact(graph)["peak"]["value"], r.peak)

if __name__ == "__main__":
    unittest.main()
