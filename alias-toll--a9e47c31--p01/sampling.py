"""Exact categorical sampling for nonnegative Python integer weights."""
from bisect import bisect_right
from itertools import accumulate


def validate(weights):
    if not weights or any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("supply a nonempty sequence of nonnegative integers")
    if not any(weights):
        raise ValueError("at least one weight must be positive")


class Cumulative:
    def __init__(self, weights):
        validate(weights)
        self.prefix = list(accumulate(weights))
        self.tickets = self.prefix[-1]

    def decode(self, ticket):
        """Decode a uniform ticket in range(self.tickets)."""
        return bisect_right(self.prefix, ticket)


class Alias:
    def __init__(self, weights):
        validate(weights)
        n = len(weights)
        total = sum(weights)
        scaled = [w * n for w in weights]
        small, large = [], []
        for i, capacity in enumerate(scaled):
            (small if capacity < total else large).append(i)
        self.cut = [total] * n
        self.donor = list(range(n))
        self.total = total
        self.tickets = total * n
        while small and large:
            low, high = small.pop(), large.pop()
            self.cut[low] = scaled[low]
            self.donor[low] = high
            scaled[high] -= total - scaled[low]
            (small if scaled[high] < total else large).append(high)

    def decode(self, ticket):
        """Decode a uniform ticket in range(self.tickets)."""
        col, offset = divmod(ticket, self.total)
        return col if offset < self.cut[col] else self.donor[col]


def audit(weights, cdf, alias):
    """Check both encoded distributions exactly in linear time."""
    n, total = len(weights), sum(weights)
    if cdf.tickets != total or alias.tickets != n * total or alias.total != total:
        raise ValueError("invalid ticket space")
    if len(cdf.prefix) != n or len(alias.cut) != n or len(alias.donor) != n:
        raise ValueError("invalid table length")
    previous = 0
    mass = [0] * n
    for i, (prefix, cut, donor) in enumerate(zip(cdf.prefix, alias.cut, alias.donor)):
        if prefix - previous != weights[i] or not 0 <= cut <= total or not 0 <= donor < n:
            raise ValueError("invalid partition")
        previous = prefix
        mass[i] += cut
        mass[donor] += total - cut
    if mass != [n * w for w in weights]:
        raise ValueError("wrong alias mass")


def expected_bisections(weights, cdf):
    """Expected bisect_right comparisons for a uniform integer ticket."""
    weighted = 0
    for index, weight in enumerate(weights):
        if weight == 0:
            continue
        ticket = cdf.prefix[index] - 1  # same search path throughout this interval
        low, high, count = 0, len(weights), 0
        while low < high:
            mid = (low + high) // 2
            if ticket < cdf.prefix[mid]:
                high = mid
            else:
                low = mid + 1
            count += 1
        weighted += count * weight
    return weighted / cdf.tickets
