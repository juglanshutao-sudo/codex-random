import tempfile
import unittest
from pathlib import Path
from experiments.challenges import counterexamples
from experiments.decimal_io import roundtrip
from experiments.edge_order import family_graph
from graph_io import Edge, Graph
from solve import solve
from verify import check

ROOT = Path(__file__).resolve().parents[1]


class Revisions(unittest.TestCase):
    def test_maximizing_indices(self):
        wrong = counterexamples()["wrong_length"]
        self.assertEqual(wrong["maximizing_k"], [3, 6])
        self.assertIn(wrong["selected_maximizing_k"], wrong["maximizing_k"])

    def test_long_json_through_both_commands(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            for digits in (4300, 4700):
                row = roundtrip(Path(scratch), digits, digits == 4300)
                self.assertEqual(row["returned_slack_digits"], digits + 1)

    def test_chain_reversed(self):
        g, oracle = family_graph("chain", 35, "reverse")
        old, stats1 = solve(g, "global")
        new, stats2 = solve(g)
        self.assertEqual((stats1["bf_scans"], stats2["bf_scans"]), (35*34, 34))
        self.assertEqual(new, old)
        self.assertEqual(new["potential"], oracle)
        self.assertEqual(check(g, new)["weight"], 0)

    def test_scc_buckets_with_multiple_incoming_edges(self):
        # An initially final-looking label gets improved by a different parent.
        edges = [(0, 1, -17), (2, 1, -40), (1, 3, -4), (3, 1, 4),
                 (3, 4, -9), (0, 4, -15), (4, 4, 11)]
        for ordered in (edges, list(reversed(edges))):
            g = Graph(6, tuple(Edge(f"{u}/{v}", u, v, w) for u, v, w in ordered))
            old, _ = solve(g, "global")
            new, stats = solve(g)
            self.assertEqual(new, old)
            self.assertEqual(new["potential"], [0, -40, 0, -44, -53, 0])
            self.assertEqual(stats["scc_cross_scans"], 4)
            self.assertEqual(check(g, new)["mean"], [0, 1])

    def test_negative_control_one_scc(self):
        g, h = family_graph("ring", 27, "reverse")
        for method in ("scc", "global"):
            cert, stats = solve(g, method)
            self.assertEqual(stats["bf_scans"], 27*26)
            self.assertEqual(cert["potential"], h)
            self.assertTrue(check(g, cert)["valid"])


if __name__ == "__main__":
    unittest.main()
