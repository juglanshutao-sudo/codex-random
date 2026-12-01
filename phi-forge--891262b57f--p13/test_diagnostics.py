import unittest

from compiler import build, verify
from ir import Diagnostic, cycle_regions
from runtime import ssa_run
from test_forge import fixture


class ReviewedCases(unittest.TestCase):
    def test_single_multiple_and_no_entry_cycles(self):
        self.assertEqual(cycle_regions(fixture("diamond")), [])
        simple, = cycle_regions(fixture("triangle"))
        self.assertEqual((simple["headers"], simple["multiple_entry"]), (["head"], False))
        pair, = cycle_regions(fixture("two_entries"))
        self.assertEqual(pair, {"blocks": ["A", "B"], "entry_edges": [["entry", "A"], ["entry", "B"]],
                                "headers": ["A", "B"], "multiple_entry": True})

    def test_wrong_edge_shows_actual_bypass(self):
        s = build(fixture("two_entries"))
        block = s["blocks"]["done"]
        dest = next(iter(block["phi"]))
        block["phi"][dest]["B"] = s["blocks"]["A"]["code"][0][0]
        with self.assertRaisesRegex(Diagnostic, r"defined at A.code\[0\].*path avoiding definition: entry -> B"):
            verify(s)

    def test_missing_and_extra_predecessors(self):
        s = build(fixture("diamond"))
        incoming = next(iter(s["blocks"]["done"]["phi"].values()))
        incoming["fake"] = incoming.pop("negative")
        with self.assertRaisesRegex(Diagnostic, r"missing=\['negative'\], extra=\['fake'\]"):
            verify(s)

    def test_fuel_boundary(self):
        s = build(fixture("two_entries"))
        with self.assertRaisesRegex(Diagnostic, "recent path .*entry -> A -> B; rerun"):
            ssa_run(s, [1, 10], 2)
        self.assertEqual(len(ssa_run(s, [1, 10], 12)[1]), 12)
