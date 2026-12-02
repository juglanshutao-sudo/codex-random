import itertools
import unittest

from alignment import dtw, linear


def exhaustive(a, b, radius):
    """Enumerate all admissible forward paths on a tiny grid."""
    n = len(a)
    def walk(i, j, cost):
        cost += (a[i] - b[j]) ** 2
        if i == j == n - 1:
            yield cost
        for dx, dy in ((1, 1), (0, 1), (1, 0)):
            x, y = i + dx, j + dy
            if x < n and y < n and abs(x - y) <= radius:
                yield from walk(x, y, cost)
    return min(walk(0, 0, 0))


class AlignmentTests(unittest.TestCase):
    def test_exhaustive_short_binary_series(self):
        for n in range(1, 5):
            traces = list(itertools.product([0, 1], repeat=n))
            for a, b in itertools.product(traces, repeat=2):
                for r in range(n):
                    result = dtw(a, b, r)
                    self.assertEqual(result.squared_cost, exhaustive(a, b, r))
                    path = result.path
                    self.assertEqual(path[0], (0, 0))
                    self.assertEqual(path[-1], (n-1, n-1))
                    self.assertTrue(all(abs(i-j) <= r for i, j in path))
                    steps = {(c-a, d-b) for (a,b), (c,d) in zip(path, path[1:])}
                    self.assertTrue(steps <= {(1,0), (0,1), (1,1)})
                    self.assertEqual(result.squared_cost, sum((a[i]-b[j])**2 for i, j in path))
                    self.assertEqual(result.cells, n*(2*r+1)-r*(r+1))

    def test_radius_extremes_and_tie_break(self):
        x, y = [0, 2, 1, 3], [1, 0, 2, 3]
        self.assertEqual(dtw(x, y, 0), linear(x, y))
        self.assertEqual(dtw(x, y, 400), dtw(x, y))
        self.assertEqual(dtw([2]*4, [2]*4).reference_times(4), list(range(4)))

    def test_bad_inputs(self):
        for x,y in [([], []), ([0], [0,1]), ([0], [float("inf")])]:
            with self.assertRaises(ValueError):
                dtw(x, y)
        for radius in [-1, True, 2.4]:
            with self.assertRaises(ValueError):
                dtw([0], [0], radius)

    def test_column_mean(self):
        from alignment import Alignment
        sample = Alignment([(0,0), (1,0), (2,1), (2,2)], 0, 4)
        self.assertEqual(sample.reference_times(3), [0.5,2,2])
