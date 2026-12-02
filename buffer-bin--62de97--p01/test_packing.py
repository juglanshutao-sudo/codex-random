import copy
import itertools
import unittest
from packing import certificate, lower_bound, optimum, placements, verify


def partition_opt(items, cap):
    """Independent exhaustive assignment of each arrival to labelled bins."""
    best = len(items)
    def place(index, loads):
        nonlocal best
        if index == len(items):
            best = min(best, len(loads))
            return
        if len(loads) >= best:
            return
        size = items[index]
        for i, load in enumerate(loads):
            if size + load <= cap:
                branch = loads.copy()
                branch[i] += size
                place(index + 1, branch)
        place(index + 1, loads + [size])
    place(0, [])
    return best


class PackingTests(unittest.TestCase):
    def test_exact_and_feasible(self):
        for n in range(6):
            for items in itertools.product((1, 3, 4), repeat=n):
                truth = partition_opt(items, 6)
                self.assertEqual(truth, optimum(items, 6))
                for batch in (1, 2, 4, 8):
                    doc = certificate(list(items), 6, batch)
                    self.assertEqual(verify(doc), doc["bins"])
                    self.assertLessEqual(lower_bound(items, 6), truth)
                    self.assertLessEqual(truth, doc["bins"])

    def test_lazy_input(self):
        def stream():
            yield from [3, 4, 1]
            self.fail("looked past the active batch")
        trace = placements(stream(), 8, 3)
        self.assertEqual([next(trace).arrival for _ in range(3)], [1, 0, 2])

    def test_ties_tail_and_empty(self):
        doc = certificate([6, 6, 4, 4, 10], 10, 2)
        self.assertEqual([p['bin'] for p in doc['placements']], [0, 1, 0, 1, 2])
        self.assertEqual([p['released'] for p in doc['placements']], [1, 1, 3, 3, 4])
        self.assertEqual(verify(certificate([], 10, 8)), 0)

    def test_tampering(self):
        original = certificate([4, 6, 9, 3], 10, 3)
        for key in ("released", "bin", "arrival", "size"):
            bad = copy.deepcopy(original)
            bad["placements"][1][key] += 1
            with self.assertRaises(ValueError):
                verify(bad)

    def test_bad_inputs_and_controls(self):
        for sizes, cap, b in [([11], 10, 2), ([True], 10, 2), ([], 0, 1), ([], 10, 0)]:
            with self.assertRaises(ValueError):
                certificate(sizes, cap, b)
        for size in (6, 10):
            self.assertEqual(certificate([size] * 10, 10, 3)["bins"], 10)


if __name__ == "__main__":
    unittest.main()
