"""Online timestamped sampling and exact rank-based evaluation."""
from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from math import isfinite
from random import Random

METHODS = ('stratified', 'pooled', 'periodic')


@dataclass
class Block:
    start: int
    seen: int = 0
    slots: list = field(default_factory=list)


class PaneSampler:
    """Maintain contiguous blocks and answer suffixes ending at the current arrival."""

    def __init__(self, method, pane, budget, horizon, seed):
        if method not in METHODS:
            raise ValueError('unknown method')
        if min(pane, budget, horizon) < 1 or pane % budget:
            raise ValueError('budget must be a positive divisor of pane; horizon must be positive')
        self.method = method
        self.block_size = pane if method == 'pooled' else pane // budget
        self.capacity = budget if method == 'pooled' else 1
        self.horizon = horizon
        self.rng = Random(seed)
        self.phase = self.rng.randrange(self.block_size) if method == 'periodic' else None
        self.blocks = deque()
        self.end = 0
        self.held = 0
        self.peak = 0
        self.peak_blocks = 0

    def add(self, value):
        if not isfinite(value):
            raise ValueError('measurements must be finite')
        index = self.end
        self.end += 1
        cutoff = self.end - self.horizon
        if self.blocks and self.blocks[0].start + self.block_size <= cutoff:
            self.held -= len(self.blocks.popleft().slots)
        if index % self.block_size == 0:
            self.blocks.append(Block(index))
        block = self.blocks[-1]
        block.seen += 1
        if self.method == 'periodic':
            if index % self.block_size == self.phase:
                block.slots.append((index, value))
                self.held += 1
        elif len(block.slots) < self.capacity:
            block.slots.append((index, value))
            self.held += 1
        else:
            draw = self.rng.randrange(block.seen)
            if draw < self.capacity:
                block.slots[draw] = (index, value)
        self.peak = max(self.peak, self.held)
        self.peak_blocks = max(self.peak_blocks, len(self.blocks))

    def active(self, width):
        if not 1 <= width <= min(self.horizon, self.end):
            raise ValueError('width must be positive and within observed, retained history')
        cutoff = self.end - width
        items = []
        for block in reversed(self.blocks):
            if block.start + block.seen <= cutoff:
                break
            if block.slots:
                # Systematic selection has fixed marginal probability 1/block_size.
                weight = self.block_size
                if self.method != 'periodic':
                    samples = len(block.slots)
                    quotient, remainder = divmod(block.seen, samples)
                    # Exact mass preserves the first crossing when the requested
                    # percentile lands precisely on a rational CDF boundary.
                    weight = Fraction(block.seen, samples) if remainder else quotient
                items.extend((v, weight) for t, v in block.slots if t >= cutoff)
        return items


def goal_rank(n, percent):
    return (n * percent + 99) // 100


def quantiles(items, percents):
    """Inverse weighted empirical CDF. Integer percent levels 1 through 100."""
    if any(not isinstance(p, int) or not 1 <= p <= 100 for p in percents):
        raise ValueError('percentiles must be integers between 1 and 100')
    if not items:
        return [None] * len(percents)
    pairs = sorted(items)
    total = sum(weight for _, weight in pairs)
    answers = [None] * len(percents)
    cursor = 0
    cumulative = pairs[0][1]
    for position in sorted(range(len(percents)), key=percents.__getitem__):
        while cursor < len(pairs)-1 and 100 * cumulative < percents[position] * total:
            cursor += 1
            cumulative += pairs[cursor][1]
        answers[position] = pairs[cursor][0]
    return answers


def rank_error(ordered, value, percent):
    if value is None:
        return 1.0
    k = goal_rank(len(ordered), percent)
    lo = bisect_left(ordered, value) + 1
    hi = bisect_right(ordered, value)
    return max(lo - k, k - hi, 0) / len(ordered)
