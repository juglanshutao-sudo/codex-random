import itertools
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from model import replay, summarize
from tierturn import POLICIES, compare, crossover, read_trace, total, workload


class ReplayTests(unittest.TestCase):
    def test_hand_count_with_initial_fill(self):
        trace = read_trace(Path(__file__).with_name("demo.csv"))
        rows = compare(trace, 1, 1)
        self.assertEqual(summarize(rows["instant"]), dict(fast=3, slow=9, copies=5, reversals=3))
        self.assertEqual(summarize(rows["hysteresis"]), dict(fast=4, slow=8, copies=1, reversals=0))
        self.assertEqual(rows["hysteresis"], rows["frozen"])

    def test_exact_gap_ties_and_victim_selection(self):
        trace = [[0]*4 + [1]*3 + [2]*2, [3]*4 + [4]*4 + [0]*2, [3]*3 + [0]]
        rows = list(replay(trace, 2, "hysteresis", 2))
        self.assertEqual(rows[1].residents, (0, 1))
        self.assertEqual(rows[2].promoted, (3,))
        self.assertEqual(rows[2].demoted, (1,))
        self.assertEqual(rows[2].residents, (0, 3))

    def test_sparse_prefix_and_one_epoch(self):
        rows = compare([[1], [2], [3]], 2, 0)
        self.assertEqual(rows["instant"][2].residents, (1, 2))
        self.assertEqual(rows["frozen"][2].residents, (1,))
        self.assertEqual(summarize(replay([[9]], 1, "instant"))["copies"], 0)

    def test_small_input_exhaustive_against_residency_oracle(self):
        for series in itertools.product(range(3), repeat=6):
            trace = [series[i:i+2] for i in (0, 2, 4)]
            for name in POLICIES:
                resident = None
                expected_reads, transitions = [], []
                for index, epoch in enumerate(trace):
                    if index and (index == 1 or name != "frozen"):
                        counts = Counter(trace[index-1])
                        challenger = min(counts, key=lambda p: (-counts[p], p))
                        width = int(name == "hysteresis")
                        if resident is None or counts[challenger] > counts[resident] + width:
                            transitions.append(1 if resident is None else 2)
                            resident = challenger
                    expected_reads.append(sum(p == resident for p in epoch))
                rows = list(replay(trace, 1, name, 1))
                self.assertEqual([r.fast for r in rows], expected_reads)
                self.assertEqual(sum(r.copies for r in rows), sum(transitions))

    def test_finite_crossing_matches_direct_pricing(self):
        rows = compare(list(workload("short-phases", 0)), 4, 6)
        h, i = (summarize(rows[p]) for p in ("hysteresis", "instant"))
        c = crossover(h, i)
        self.assertAlmostEqual(c["price"], 148/11)
        self.assertAlmostEqual(total(h, c["price"]), total(i, c["price"]))
        self.assertGreater(total(h, 4), total(i, 4))
        self.assertLess(total(h, 16), total(i, 16))
        self.assertEqual(crossover(i, h)["cheaper_above"], "second")
        self.assertEqual(crossover(h, h), {"relation": "equal everywhere"})

    def test_conservation_and_zero_margin(self):
        trace = list(workload("reversal", 7))
        rows = compare(trace, 4, 0)
        self.assertEqual(rows["hysteresis"], rows["instant"])
        for name in POLICIES:
            residents = set()
            for e, requests in zip(rows[name], trace):
                self.assertFalse(residents.intersection(e.promoted))
                self.assertTrue(set(e.demoted).issubset(residents))
                residents.update(e.promoted)
                residents.difference_update(e.demoted)
                self.assertEqual(set(e.residents), residents)
                self.assertLessEqual(len(residents), 4)
                self.assertEqual(e.fast + e.slow, len(requests))

    def test_invalid_csv_and_options(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.csv"
            for body in ("", "epoch,page\n", "epoch,page\n2,0\n",
                         "epoch,page\n0,1\n2,1\n", "epoch,page\n0,-1\n", "epoch,page\n0,\n"):
                p.write_text(body)
                with self.assertRaises(ValueError):
                    read_trace(p)
        with self.assertRaises(ValueError):
            list(replay([[1]], 0, "instant"))


if __name__ == "__main__":
    unittest.main()
