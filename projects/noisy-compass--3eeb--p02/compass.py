"""Exact discrete threshold policies. Each query returns whether theta < cut."""
from bisect import bisect_left
from itertools import accumulate


class MedianPolicy:
    """An integer likelihood representation for the two registered flip rates."""

    def __init__(self, size, odds):
        self.size = size
        self.odds = odds
        self.weights = [1] * size
        self.cdf = list(accumulate(self.weights))

    def query(self):
        total = self.cdf[-1]
        crossing = bisect_left(self.cdf, (total + 1) // 2) + 1
        upper = min(self.size - 1, crossing)
        lower = max(1, upper - 1)
        return min((lower, upper), key=lambda k: abs(2 * self.cdf[k - 1] - total))

    def observe(self, cut, left):
        start, end = (0, cut) if left else (cut, self.size)
        for k in range(start, end):
            self.weights[k] *= self.odds
        self.cdf = list(accumulate(self.weights))

    def quantile(self, numerator, denominator):
        threshold = (self.cdf[-1] * numerator + denominator - 1) // denominator
        return bisect_left(self.cdf, threshold)

    def estimate(self):
        return self.quantile(1, 2), self.quantile(1, 20), self.quantile(19, 20)


BUDGETS = (18, 30, 42)


def hard_search(size, repeats, ask):
    low, high = 0, size - 1
    for count in repeats:
        cut = (low + high + 1) // 2
        if sum(ask(cut) for _ in range(count)) > count // 2:
            high = cut - 1
        else:
            low = cut
    assert low == high
    return low


def schedules(budget):
    repeats = budget // 6
    return {"uniform": [repeats] * 6,
            "front": [repeats + 2] * 2 + [repeats] * 2 + [repeats - 2] * 2}
