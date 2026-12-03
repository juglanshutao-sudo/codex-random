import unittest
from pathlib import Path

from ablation import MatchedControls, read_study
from frontier import run_grid, runs

class FrontierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        meta, splits = read_study(Path(__file__).parent / "evidence/frozen")
        cls.rows, cls.groups, cls.days, cls.jitters, cls.crossings = run_grid(
            splits["test"], MatchedControls(meta, splits), range(15, 17), 7, 731)

    def test_known_boundary_and_pointwise_uncertainty(self):
        a, b = self.rows[:2]
        self.assertAlmostEqual(a["delta"], -2.2958984375)
        self.assertAlmostEqual(b["delta"], 0.11630063657407436)
        self.assertLess(a["high"], 0)
        self.assertLess(b["low"], 0)
        self.assertGreater(b["high"], 0)
        self.assertEqual([r["classification"] for r in runs([a, b], "pointwise")], ["saving","unresolved"])

    def test_denominators_and_component_conservation(self):
        for r in self.rows:
            g = [c for c in self.groups if c["panel"] == r["panel"] and c["shift_s"] == r["shift_s"]]
            self.assertAlmostEqual(sum(c["delta_minutes_per_pulse"] for c in g), r["delta"])
            self.assertEqual([c["people"] for c in g], [5032, 22050, 72940])
            for c in g:
                self.assertAlmostEqual(c["delta_seconds_per_person"] * c["people"] / 60,
                                       c["delta_minutes_per_pulse"] * 768)

    def test_boundary_counts_and_jitter(self):
        self.assertEqual(len(self.jitters), 768)
        self.assertTrue(all(-7 <= x["jitter_s"] <= 7 for x in self.jitters))
        for rule, target in (("distribution", 694), ("adjusted", 462)):
            self.assertEqual(sum(r["missed_increase"] for r in self.crossings
                                 if r["panel"] == "aligned" and r["rule"] == rule), target)
