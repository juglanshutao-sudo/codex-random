import unittest
from dataclasses import replace
from pathlib import Path

from ablation import MatchedControls, METHODS, read_study

class AblationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest, cls.splits = read_study(Path(__file__).parent / "evidence/frozen")
        cls.model = MatchedControls(manifest, cls.splits)

    def test_same_offsets_as_separate_enumeration(self):
        self.assertEqual(self.model.grouped.offset, 30)
        self.assertEqual({q: m.offset for q, m in self.model.by_quality.items()},
                         {"steady": 15, "variable": 45})

    def test_unconditioned_methods_ignore_quality(self):
        for p in self.splits["test"]:
            q = "variable" if p.signal.quality == "steady" else "steady"
            other = replace(p, signal=replace(p.signal, quality=q))
            for method in ("global_point", "pooled_distribution"):
                self.assertEqual(self.model.action(method, p), self.model.action(method, other))

    def test_future_time_is_unobserved(self):
        for p in self.splits["test"][:100]:
            for m in METHODS:
                self.assertEqual(self.model.action(m, replace(p, arrival=1)),
                                 self.model.action(m, replace(p, arrival=119)))
