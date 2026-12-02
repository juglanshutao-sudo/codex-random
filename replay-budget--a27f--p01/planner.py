"""Cost-sensitive static segmentation and persistent nested checkpoint plans."""
from dataclasses import dataclass
from functools import cache
from itertools import accumulate
from typing import Iterable
from engine import Action, periodic, static_actions

METHODS = ("none", "periodic", "quantile", "static", "bisection", "nested")


@dataclass
class Plan:
    actions: Iterable[Action]
    predicted_replay: int
    cuts: tuple[int, ...] | None = None


def plan(weights: list[int], slots: int, method: str) -> Plan:
    n = len(weights)
    if not n or slots < 0 or any(type(w) is not int or w <= 0 for w in weights):
        raise ValueError("need positive integer weights and nonnegative slots")
    slots = min(slots, n - 1)
    prefix = [0, *accumulate(weights)]
    moment = [0, *accumulate(i * w for i, w in enumerate(weights))]

    def segment(left, right):
        # Edge i is replayed right-1-i times for targets in [left, right).
        return (right - 1) * (prefix[right] - prefix[left]) - moment[right] + moment[left]

    @cache
    def static_dp(right, groups):
        if groups == 1:
            return segment(0, right), 0
        return min((static_dp(cut, groups - 1)[0] + segment(cut, right), cut)
                   for cut in range(groups - 1, right))

    if method in ("none", "periodic", "quantile", "static"):
        cuts = []
        groups = slots + 1
        if method == "periodic":
            cuts = list(periodic(n, slots))
        elif method == "quantile":
            for j in range(1, groups):
                lower = cuts[-1] + 1 if cuts else 1
                upper = n - (groups - j)
                cuts.append(min(range(lower, upper + 1),
                                key=lambda k: abs(groups * prefix[k] - j * prefix[n])))
        elif method == "static":
            right = n
            for count in range(groups, 1, -1):
                right = static_dp(right, count)[1]
                cuts.append(right)
            cuts.reverse()
        bounds = [0, *cuts, n]
        replay = sum(segment(l, r) for l, r in zip(bounds, bounds[1:]))
        static_dp.cache_clear()
        return Plan(static_actions(n, tuple(cuts)), replay, tuple(cuts))

    if method not in ("bisection", "nested"):
        raise ValueError(f"unknown method {method}")

    @cache
    def nested_dp(left, high, free):
        # Serve targets high through left, with x_left already recoverable.
        width = high - left
        if width <= 1 or free >= width - 1:
            return prefix[high] - prefix[left], "store-all", 0
        if free == 0:
            cost = segment(left, high) + prefix[high] - prefix[left]
            return cost, "from-base", 0
        splits = range(left + 1, high + 1)
        if method == "bisection":
            splits = ((left + high + 1) // 2,)
        cost, pivot = min(
            (prefix[k] - prefix[left] + nested_dp(k, high, free - 1)[0]
             + nested_dp(left, k - 1, free)[0], k) for k in splits
        )
        return cost, "split", pivot

    def emit(left, high, free):
        _, kind, pivot = nested_dp(left, high, free)
        if kind == "from-base":
            for target in range(high, left - 1, -1):
                yield "restore", left
                yield "advance", target
                yield "visit", target
        elif kind == "store-all":
            yield "restore", left
            for k in range(left + 1, high):
                yield "advance", k
                yield "save", k
            yield "advance", high
            yield "visit", high
            for target in range(high - 1, left - 1, -1):
                yield "restore", target
                yield "visit", target
                if target > left:
                    yield "drop", target
        else:
            yield "restore", left
            yield "advance", pivot
            yield "save", pivot
            yield from emit(pivot, high, free - 1)
            yield "drop", pivot
            yield from emit(left, pivot - 1, free)

    predicted = nested_dp(0, n, slots)[0] - prefix[n]
    actions = list(emit(0, n, slots))
    nested_dp.cache_clear()
    return Plan(actions, predicted)
