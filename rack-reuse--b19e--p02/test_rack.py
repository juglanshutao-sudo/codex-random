"""Accounting controls and an independently expressed residual-credit oracle."""
import itertools
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import rack


def subtracting_oracle(trace, capacity):
    # Pay down every entry on each eviction; there is no global floor.
    resident = {}
    decisions = []
    for index, (key, size) in enumerate(trace):
        victims = []
        if size > capacity:
            decisions.append(("bypass", victims))
            continue
        hit = key in resident
        while not hit and size + sum(r[2] for r in resident.values()) > capacity:
            victim = min(resident, key=resident.get)
            price = resident.pop(victim)[0]
            victims.append(victim)
            for other in resident.values():
                other[0] -= price
        resident[key] = [Fraction(1, size), index, size]
        decisions.append(("hit" if hit else "miss", victims))
    return decisions


class Tests(unittest.TestCase):
    def test_residual_credit_oracle(self):
        catalog = (("A", 1), ("B", 2), ("C", 3))
        for trace in itertools.product(catalog, repeat=5):
            for capacity in (0, 2, 3, 4, 5, 6):
                cache = rack.GreedyDual(capacity, "unit")
                actual = []
                for index, (key, size) in enumerate(trace):
                    actual.append(cache.access(key, size, index))
                    self.assertLessEqual(cache.used, capacity)
                    self.assertEqual(cache.used, sum(entry[2] for entry in cache.resident.values()))
                self.assertEqual(actual, subtracting_oracle(trace, capacity))

    def test_witnesses(self):
        for suffix, expected in [("A", (0, 1)), ("B", (2, 0))]:
            sizes = {"A": 1, "B": 2, "C": 1}
            trace = [(key, sizes[key]) for key in "ABC" + suffix]
            stats = rack.simulate(trace, 3)
            self.assertEqual(tuple(stats[p]["hit_bytes"] for p in ("lru", "gd-unit")), expected)
            self.assertEqual(stats["lru"], stats["gd-bytes"])

    def test_warmup_and_bypass(self):
        trace = [("A", 2), ("B", 3), ("A", 2)]
        for stats in rack.simulate(trace, 2, warmup=1).values():
            self.assertEqual((stats["requested_bytes"], stats["hit_bytes"], stats["hits"],
                              stats["requests"], stats["evictions"], stats["bypasses"]), (5,2,1,2,0,1))
        self.assertEqual(rack.simulate(trace, 0)["lru"]["bypasses"], 3)

    def test_read_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.csv"
            for data in ("", "id,size\n", "id,size\n,1", "id,size\na,-1",
                         "id,size\na,0", "id,size\na,1,2", "id,size\na,1\na,2"):
                path.write_text(data)
                with self.assertRaises(ValueError):
                    rack.read_trace(path)

    def test_paired_layouts_and_roundtrip(self):
        traces = [rack.generated(11, layout) for layout in rack.LAYOUTS]
        ids = [k for k, _ in traces[0]]
        for trace in traces:
            self.assertEqual([k for k, _ in trace], ids)
            self.assertEqual(sorted(dict(trace).values()), [1024]*32+[2048]*32+[4096]*32+[8192]*32)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            path.write_text(rack.encode(traces[1]))
            self.assertEqual(rack.read_trace(path), traces[1])

if __name__ == "__main__":
    unittest.main()
