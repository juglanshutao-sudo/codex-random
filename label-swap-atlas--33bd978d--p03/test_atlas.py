import unittest

from atlas import Feature, Map, graph, first_fit, swap_search, exact, low_degree
from corpus import map_case, witnesses
from verify import direct_optimum, validate


class AtlasTest(unittest.TestCase):
    def test_witnesses(self):
        for case, expected in zip(witnesses(), [(1, 2, 2), (2, 2, 3)]):
            g = graph(case)
            got = [len(f(g).picks) for f in (first_fit, swap_search, exact)]
            self.assertEqual(got, list(expected))
            self.assertEqual(len(low_degree(g).picks), expected[-1])
            self.assertEqual(direct_optimum(case), expected[-1])

    def test_edge_and_corner_contact(self):
        case = Map("touch", 4, 4, tuple(
            Feature(i, x, y, 2, 2, ("NE",))
            for i, (x, y) in enumerate([(0, 0), (2, 0), (0, 2), (2, 2)])
        ))
        self.assertEqual(len(exact(graph(case)).picks), 4)

    def test_inside_point_and_boundary(self):
        case = Map("inside", 5, 5, (Feature(0, 0, 0, 4, 4, ("NE",)),
                                    Feature(1, 1, 1, 1, 1, ("NE",))))
        self.assertEqual([v.i for v in graph(case).candidates], [1])
        for case in [Map("none", 1, 1, ()), Map("large", 1, 1, (Feature(0, 0, 0, 8, 4),))]:
            self.assertEqual(len(exact(graph(case)).picks), 0)

    def test_tiny_oracle(self):
        for seed in range(12):
            for family in ("sparse", "corridor", "cluster"):
                case = map_case(family, seed, n=6)
                g = graph(case)
                result = exact(g)
                self.assertEqual(len(result.picks), direct_optimum(case), case.name)
                for solver in (first_fit, swap_search, low_degree, exact):
                    picks = [g.candidates[v] for v in solver(g).picks]
                    validate(case, [(c.i, c.corner) for c in picks])
                    self.assertLessEqual(len(picks), len(result.picks))

    def test_swaps_and_reversal(self):
        case = witnesses()[0]
        g = graph(case)
        self.assertEqual(swap_search(g, budget=0).picks, first_fit(g).picks)
        reversed_g = graph(case.reversed())
        self.assertEqual(len(exact(reversed_g).picks), 2)
        self.assertEqual(len(first_fit(reversed_g).picks), 2)


if __name__ == "__main__":
    unittest.main()
