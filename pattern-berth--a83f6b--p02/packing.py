"""Irrevocable, one-item-at-a-time packing in bins of capacity ten."""
from collections import deque
from fractions import Fraction
from typing import NamedTuple


def size(value):
    if type(value) is not int or value not in (4, 6):
        raise ValueError(f"expected an integer item of size 4 or 6, got {value!r}")
    return value


def reserve_rate(history):
    small = large = 0
    for value in history:
        if size(value) == 4:
            small += 1
        else:
            large += 1
    if small + large == 0:
        raise ValueError("history must contain at least one observed item")
    return min(Fraction(1), Fraction(large, small)) if small else Fraction(1)


class BinLedger:
    def __init__(self):
        self.loads = []

    def insert(self, item, partner, waiting):
        if partner:
            index = partner.popleft()
            self.loads[index] += item
        else:
            index = len(self.loads)
            self.loads.append(item)
            waiting.append(index)
        return index + 1, 10 - self.loads[index]


class BestFit(BinLedger):
    def __init__(self):
        super().__init__()
        self.small = deque()
        self.large = deque()

    def place(self, item):
        size(item)
        if item == 6:
            return self.insert(item, self.small, self.large)
        # A six leaves less space than a four. Queues preserve earliest-bin ties.
        partner = self.large if self.large else self.small
        return self.insert(item, partner, self.small)


class Reservations(BinLedger):
    def __init__(self, rate):
        super().__init__()
        self.rate = rate
        self.credit = 0
        self.mixed_small = deque()
        self.mixed_large = deque()
        self.pair_small = deque()

    def place(self, item):
        size(item)
        if item == 6:
            return self.insert(item, self.mixed_small, self.mixed_large)
        self.credit += self.rate.numerator
        if self.credit >= self.rate.denominator:
            self.credit -= self.rate.denominator
            return self.insert(item, self.mixed_large, self.mixed_small)
        return self.insert(item, self.pair_small, self.pair_small)


class Frame(NamedTuple):
    step: int
    size: int
    best_bin: int
    best_remaining: int
    best_count: int
    reserve_bin: int
    reserve_remaining: int
    reserve_count: int


def replay(history, stream):
    best = BestFit()
    reserve = Reservations(reserve_rate(history))
    frames = []
    for step, item in enumerate(stream, 1):
        b, rb = best.place(item)
        p, rp = reserve.place(item)
        frames.append(Frame(step, item, b, rb, len(best.loads), p, rp, len(reserve.loads)))
    return frames


def offline_optimum(small, large):
    return max(large, (small + large + 1) // 2)


def predicted_cost(small, large, rate):
    marked = small * rate.numerator // rate.denominator
    return max(large, marked) + (small - marked + 1) // 2


def audit(history, stream, frames):
    """Independently choose each bin by scanning old loads, then check the trace."""
    rate = reserve_rate(history)
    reserve_pools = []
    ledgers = {"best": [], "reserve": []}
    small = large = 0
    for i, (item, frame) in enumerate(zip(stream, frames, strict=True), 1):
        if size(item) != frame.size or frame.step != i:
            raise ValueError(f"misidentified arrival at step {i}")
        small += item == 4
        large += item == 6
        # Infer the pool from the cumulative integer quota instead of replaying credits.
        mixed = item == 6 or (small * rate.numerator // rate.denominator >
                              (small - 1) * rate.numerator // rate.denominator)
        for name, loads in ledgers.items():
            if name == "best":
                fits = ((10 - load - item, j) for j, load in enumerate(loads) if load + item <= 10)
                expected = min(fits, default=(0, len(loads)))[1]
            else:
                partner_load = 10 - item if mixed else 4
                expected = next((j for j, load in enumerate(loads)
                                 if load == partner_load and reserve_pools[j] == mixed), len(loads))
                if expected == len(loads):
                    reserve_pools.append(mixed)
            if getattr(frame, name + "_bin") != expected + 1:
                raise ValueError(f"wrong {name} policy placement at step {i}: expected bin {expected + 1}")
            index = getattr(frame, name + "_bin") - 1
            if index == len(loads):
                loads.append(0)
            if not 0 <= index < len(loads):
                raise ValueError(f"invalid {name} bin at step {i}")
            loads[index] += item
            space = 10 - loads[index]
            if space < 0 or space != getattr(frame, name + "_remaining"):
                raise ValueError(f"invalid {name} load at step {i}")
            if len(loads) != getattr(frame, name + "_count"):
                raise ValueError(f"invalid {name} bin count at step {i}")
    optimum = offline_optimum(small, large)
    if min(map(len, ledgers.values())) < optimum:
        raise ValueError("packing claims to beat the certified lower bound")
    if len(ledgers["reserve"]) != predicted_cost(small, large, rate):
        raise ValueError("reservation trace disagrees with independent pattern count")
    return optimum
