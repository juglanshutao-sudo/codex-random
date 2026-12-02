import unittest
from collections import Counter

from verify_orders import census, check_orders, read_case


class VersionOrderTest(unittest.TestCase):
    def test_all_schedules_vs_direct_serial_store(self):
        rows = list(census())
        self.assertEqual(Counter(r[0] for r in rows), {"on-call": 70, "same-value": 70,
                                                        "unconditional": 70, "contested": 35})
        self.assertTrue(any(r[3] and not r[4] for r in rows))
        self.assertTrue(any(r[4] and not r[5] for r in rows))

    def test_three_way_cycle_matches_source_events(self):
        r = check_orders(read_case("ring"))
        edges = r["version_order"]["cycle"]
        self.assertEqual([(e["before"], e["after"], e["key"]) for e in edges],
                         [("A", "B", "y"), ("B", "C", "z"), ("C", "A", "x")])
        for e in edges:
            read, write = (r["trace"][e[field] - 1] for field in ("read_step", "write_step"))
            self.assertEqual((read["tx"], read["read"], read["version"]), (e["before"], e["key"], 0))
            self.assertEqual((write["tx"], write["version"]), (e["after"], e["new_version"]))
        self.assertEqual(len(r["serial"]), 6)
        self.assertTrue(all(s["final_invariant"]["holds"] for s in r["serial"]))

    def test_read_only_transaction_on_mixed_cycle(self):
        c = {"initial": {"x": 0, "y": 0}, "invariant": {"sum": ["x", "y"], "at_least": 0},
             "transactions": {"C": [{"read": "y", "as": "r"}, {"write": "x", "value": 1}],
                              "B": [{"write": "y", "value": 1}],
                              "A": [{"read": "x", "as": "x"}, {"read": "y", "as": "y"}]},
             "schedule": [["C", "begin"], ["C", "next"], ["C", "next"], ["B", "begin"],
                          ["B", "next"], ["B", "commit"], ["A", "begin"], ["A", "next"],
                          ["A", "next"], ["A", "commit"], ["C", "commit"]]}
        r = check_orders(c)
        self.assertCountEqual([e["kind"] for e in r["version_order"]["cycle"]], ["rw", "rw", "wr"])

    def test_own_reads_and_aborted_writes_do_not_constrain_order(self):
        r = check_orders(read_case("visibility"))
        self.assertTrue(all(e["before"] != e["after"] for e in r["version_order"]["edges"]))
        self.assertFalse(any("cancel" in (e["before"], e["after"]) for e in r["version_order"]["edges"]))
        self.assertEqual(r["version_order"]["compatible_serial_orders"], [["reader", "writer"]])

    def test_adjacent_writes_enforce_original_writer_order(self):
        c = read_case("contested")
        c["schedule"] = [[n, a] for n, p in c["transactions"].items()
                         for a in ["begin"] + ["next"] * len(p) + ["commit"]]
        r = check_orders(c)
        self.assertEqual([e["kind"] for e in r["version_order"]["edges"]], ["ww"])
