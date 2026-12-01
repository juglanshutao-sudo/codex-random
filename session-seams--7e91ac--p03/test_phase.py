import unittest
from collections import Counter
from dataclasses import replace

from phase_sweep import phase_scores
from seams import Event, metrics, partition, score


class PhaseTests(unittest.TestCase):
    def test_all_origins_against_direct_repartition_with_ties_and_interleaving(self):
        streams = [([Event(str(u), str(i), t) for i, t in enumerate(times)], truth)
                   for u, (times, truth) in enumerate([
                       ([0, 3, 3, 7], ["a", "b", "a", "a"]),
                       ([3, 4, 7, 11], ["a", "a", "b", "b"])])]
        for width in (1, 2, 4, 7, 12):
            expected = []
            for phase in range(width):
                totals = {method: Counter() for method in ("gap", "clock")}
                for events, labels in streams:
                    shifted = [replace(e, time=e.time + phase) for e in events]
                    for method in totals:
                        totals[method].update(score(labels, partition(shifted, method, width)))
                expected.append(metrics(totals["gap"])["pair_f1"] - metrics(totals["clock"])["pair_f1"])
            self.assertEqual(list(phase_scores(streams, width)), expected)

    def test_undefined_rates(self):
        self.assertIsNone(metrics(score([1, 1], [1, 1]))["boundary_merge_rate"])
        self.assertIsNone(metrics(score([1, 2], [1, 1]))["boundary_split_rate"])
