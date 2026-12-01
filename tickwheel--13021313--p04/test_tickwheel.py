import random
import unittest

from queues import Calendar, BinaryHeap, Work
from tickwheel import ENGINES, WORKLOADS, measured, oracle, tape


class Queues(unittest.TestCase):
    def test_fifo_boundaries_and_long_skip(self):
        w = Work()
        q = Calendar(3, 2, work=w)
        keys = [(20, 0), (1, 1), (0, 2), (2, 3), (20, 4), (20000, 5)]
        for key in keys:
            q.push(key)
        self.assertEqual([q.pop() for _ in keys], sorted(keys))
        self.assertGreater(w.fallback_pops, 0)
        self.assertLessEqual(w.probes, 6 * len(keys))
        with self.assertRaises(IndexError):
            q.pop()
        with self.assertRaises(ValueError):
            q.push((0, 9))

    def test_live_rebin_and_drain(self):
        for p in WORKLOADS:
            initial, delays = tape(p, 31, 1025, 1337)
            expected = oracle(initial, delays)
            for e in ENGINES:
                work, widths = measured(e, initial, delays, expected)
                if e == "adaptive-8" and p == "switch":
                    self.assertGreater(work.rebuilds, 1)
                    self.assertEqual(len(widths), 8)

    def test_dynamic_interleaving_matches_sorted_list(self):
        for queue in (BinaryHeap(), Calendar(1, 3, adaptive=True), Calendar(17, 2, adaptive=True)):
            rng = random.Random(2322)
            pending, now = [], 0
            for seq in range(2200):
                if pending and rng.random() < .45:
                    goal = min(pending)
                    pending.remove(goal)
                    self.assertEqual(queue.pop(), goal)
                    now = goal[0]
                else:
                    key = (now + rng.choice((0, 1, 16, 10**12)), seq)
                    pending.append(key)
                    queue.push(key)
            self.assertEqual([queue.pop() for _ in pending], sorted(pending))

    def test_hand_derived_new_zero_delay_joins_fifo(self):
        expected = [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)]
        self.assertEqual(oracle([0, 0], [0, 0, 0]), expected)
        for engine in ENGINES:
            measured(engine, [0, 0], [0, 0, 0], expected)
