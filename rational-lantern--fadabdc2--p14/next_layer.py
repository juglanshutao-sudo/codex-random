"""Find the next distinct reduced-denominator layer in a finite interval."""
from fractions import Fraction
from math import ceil, floor

from intervals import Interval
from solver import solve


def next_layer(interval):
    minimum = solve(interval)
    doc = {"format": "rational-lantern/next-1", "interval": str(interval), "minimum": minimum}
    if interval.low == interval.high:
        return dict(doc, result=None, proof={"kind": "exhausted"})
    primary = minimum["result"]
    if primary["numerators"][0] != primary["numerators"][1]:
        # Two integers guarantee a half-integer between them, hence q₂ = 2.
        low, high = 2*interval.low, 2*interval.high
        first = ceil(low) if interval.left_closed else floor(low) + 1
        last = floor(high) if interval.right_closed else ceil(high) - 1
        first += (first % 2 == 0)
        last -= (last % 2 == 0)
        return dict(doc, result={"denominator": "2", "first": str(first), "last": str(last), "step": "2"},
                    proof={"kind": "half-integers"})

    pivot = Fraction(primary["witness"])
    left = solve(Interval(interval.low, pivot, interval.left_closed, False))
    right = solve(Interval(pivot, interval.high, False, interval.right_closed))
    branches = [part["result"] for part in (left, right) if part["result"] is not None]
    q = min(int(part["denominator"]) for part in branches)
    winners = [int(part["numerators"][0]) for part in branches if int(part["denominator"]) == q]
    result = {"denominator": str(q), "first": str(winners[0]), "last": str(winners[-1]),
              "step": str(winners[-1] - winners[0] or 1)}
    return dict(doc, result=result, proof={"kind": "split", "left": left, "right": right})
