from pathlib import Path
import unittest

from decisions import explain
from elimination import exact_trace, trace
from formats import Graph, parse_graph


class DecisionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        samples = Path(__file__).resolve().parents[1] / "examples"
        cls.gap = parse_graph((samples / "min-fill-gap.gr").read_text())
        cls.separate = parse_graph((samples / "separate-cycles.gr").read_text())

    def test_greedy_loss_and_tie(self):
        report = explain(self.gap)
        self.assertEqual((report["exact_width"], report["gap"]), (4, 1))
        loss = report["first_loss"]
        self.assertEqual((loss["step"], loss["chosen"], loss["prefix_before"]), (2, 1, [8]))
        self.assertEqual({r["fill_count"] for r in loss["choices"]}, {3})
        self.assertEqual([r["vertex"] for r in loss["choices"] if r["attainable_width"] == 4], [3, 4, 6])
        for row in loss["choices"]:
            self.assertEqual(trace(self.gap, [8, *row["optimal_completion"]])["width"], row["attainable_width"])

    def test_empty_or_partial_prefix(self):
        before = explain(self.gap, [])
        self.assertEqual(len(before["next_choices"]), 8)
        self.assertIsNone(before["first_loss"])
        for prefix in ([8], [8, 3]):
            self.assertIsNone(explain(self.gap, prefix)["first_loss"])
        report = explain(Graph(0, ()), [])
        self.assertEqual((report["gap"], report["attainable_width"], report["next_choices"]), (0, -1, []))
        for invalid in ([1, 1], [0], [9]):
            with self.assertRaisesRegex(ValueError, "distinct vertices"):
                explain(self.gap, invalid)

    def test_separate_components(self):
        run = exact_trace(self.separate)
        self.assertEqual(run["width"], 2)
        self.assertEqual([p["width"] for p in run["components"]], [2, 2, 2, 2, 0, 0])
        report = explain(self.separate, [49, 50])
        self.assertIsNone(report["first_loss"])
        self.assertEqual(report["attainable_width"], 2)
        self.assertEqual(len(report["next_choices"]), 48)
