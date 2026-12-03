import unittest

from boundaries import analyze


class BoundaryTests(unittest.TestCase):
    def test_paired_causes_and_cutoffs(self):
        _, rows, events = analyze()
        self.assertEqual([r["to_D"] for r in rows if r["delta"] < 0], [12,20,24,28,30,36])
        change = next(r for r in rows if r["to_D"] == 24)
        self.assertEqual([change[k] for k in ("rescued", "new_both", "new_exact_only")], [5,1,0])
        rescued = {e["q"] for e in events if e["to_D"] == 24 and e["event"] == "rescued"}
        self.assertEqual(rescued, {"3/8", "7/8", "7/24", "13/24", "19/24"})
        for r in rows:
            self.assertEqual(r["gap_after"] - r["gap_before"], r["new_exact_only"] - r["rescued"])

    def test_single_target(self):
        summary, transitions, events = analyze(1, 2)
        self.assertTrue(all(row["exact"] == row["greedy"] == 1 for row in summary))
        self.assertEqual(len(transitions), 38)
        self.assertEqual(events, [])
