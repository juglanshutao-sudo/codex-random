"""Beat phase and its inverse for an interval with piecewise-linear speed."""
from bisect import bisect_left
from itertools import accumulate, pairwise
from math import sqrt


class Interval:
    """Weights at equal spacings in physical time, normalised by their integral."""

    def __init__(self, weights):
        self.weights = tuple(weights)
        self.cells = len(weights) - 1
        self.area = [0.0, *accumulate((a + b) / 2 for a, b in pairwise(weights))]

    def fraction(self, u):
        """Fraction of the phrase already played at fraction u of elapsed time."""
        if not 0 <= u <= 1:
            raise ValueError("time fraction outside interval")
        idx = min(int(u * self.cells), self.cells - 1)
        x = u * self.cells - idx
        a, b = self.weights[idx:idx + 2]
        return (self.area[idx] + x * (a + (b - a) * x / 2)) / self.area[-1]

    def time(self, fraction):
        """Elapsed time fraction at a beat fraction; stable positive quadratic root."""
        if not 0 <= fraction <= 1:
            raise ValueError("beat fraction outside interval")
        target = fraction * self.area[-1]
        idx = max(bisect_left(self.area, target) - 1, 0)
        remainder = target - self.area[idx]
        a, b = self.weights[idx:idx + 2]
        disc = max(0, a * a + 2 * (b - a) * remainder)
        x = 2 * remainder / (a + sqrt(disc))
        return (idx + x) / self.cells

    def bpm(self, u, beats, seconds):
        idx = min(int(u * self.cells), self.cells - 1)
        a, b = self.weights[idx:idx + 2]
        weight = a + (b - a) * (u * self.cells - idx)
        return weight * self.cells / self.area[-1] * beats / seconds * 60
