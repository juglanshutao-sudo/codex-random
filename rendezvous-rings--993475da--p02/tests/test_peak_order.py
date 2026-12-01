import unittest
from experiment import replay
from report import report


class PeakOrdering(unittest.TestCase):
    def test_integer_order_survives_display_rounding(self):
        cfg = {"seeds": [11], "virtual_nodes": [128], "cases": [
            {"name": "near-one", "nodes": 16, "keys": 4096,
             "hot_share": "99999999999999999999/100000000000000000000"}]}
        rows, nodes = replay(cfg)
        peaks = {method: max(n["units"] for n in nodes
                             if n["event"] == "base" and n["method"] == method)
                 for method in ("hrw", "ring")}
        self.assertEqual(peaks["hrw"] - peaks["ring"], 19)
        self.assertIn("reversed the ranking on **1/1**", report(cfg, rows))
