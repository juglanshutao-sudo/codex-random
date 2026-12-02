import unittest

from disk import POLICIES, metrics, simulate
from study import workload


class DiskTests(unittest.TestCase):
    def test_freeze(self):
        rows = [(0, 32), (0, 0), (2, 32)]
        self.assertEqual([e.id for e in simulate(rows, "look")], [0, 2, 1])
        frozen = simulate(rows, "frozen")
        self.assertEqual([(e.id, e.start, e.batch) for e in frozen], [(0, 0, 1), (1, 2, 1), (2, 36, 2)])
        self.assertEqual(metrics(frozen), dict(seek=64, max_wait=34, finish=70))

    def test_ties_idle_and_direction(self):
        rows = [(20, 32), (0, 33), (0, 30), (0, 33), (20, 32)]
        for policy in ("look", "frozen"):
            events = simulate(rows, policy)
            self.assertEqual([e.id for e in events], [1, 3, 2, 0, 4])
            self.assertEqual(events[3].start, 20)
        self.assertEqual([e.id for e in simulate(rows, "fcfs")], [1, 2, 3, 0, 4])

    def test_clock_invariants(self):
        for kind in ("hot", "dense", "loose"):
            for p in POLICIES:
                rows = workload(kind, 4)
                events = simulate(rows, p)
                self.assertEqual(sorted(e.id for e in events), list(range(len(rows))))
                t, head = 0, 32
                for e in events:
                    self.assertEqual((e.arrival, e.track), rows[e.id])
                    self.assertGreaterEqual(e.start, max(t, e.arrival))
                    self.assertEqual(e.finish - e.start, 2 + abs(e.track - head))
                    self.assertEqual(e.wait, e.start - e.arrival)
                    t, head = e.finish, e.track

    def test_domain(self):
        self.assertEqual(simulate([], "frozen"), [])
        for trace in [[(-1, 32)], [(2, 64)], [(1.5, 1)]]:
            with self.assertRaises(ValueError):
                simulate(trace, "look")
        with self.assertRaises(ValueError):
            simulate([], "look", 0)
