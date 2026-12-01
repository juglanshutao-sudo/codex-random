"""Integer shortest paths and independent first-octant formulas."""
from dataclasses import dataclass
from fractions import Fraction
import heapq
import math


@dataclass(frozen=True)
class Mask:
    name: str
    axis: int
    diagonal: int
    knight: int
    low_squared: Fraction
    high_squared: Fraction

    def steps(self):
        moves = [(1, 0, self.axis)]
        if self.diagonal:
            moves.append((1, 1, self.diagonal))
        if self.knight:
            moves.append((2, 1, self.knight))
        steps = set()
        for dx, dy, cost in moves:
            for a, b in ((dx, dy), (dy, dx)):
                for sign_x in (-1, 1):
                    for sign_y in (-1, 1):
                        steps.add((a * sign_x, b * sign_y, cost))
        return sorted(steps)

    def ticks(self, dx, dy):
        x, y = max(abs(dx), abs(dy)), min(abs(dx), abs(dy))
        if self.knight:
            if x >= 2*y:
                return self.axis*(x-2*y) + self.knight*y
            return self.knight*(x-y) + self.diagonal*(2*y-x)
        if self.diagonal:
            return self.axis*(x-y) + self.diagonal*y
        return self.axis*(x+y)

    @property
    def minimax_scale(self):
        return 2 / (math.sqrt(self.low_squared) + math.sqrt(self.high_squared))

    def certified(self, first_sq, second_sq):
        # Compare squared inequalities using integers to preserve strict ties.
        hi, lo = self.high_squared, self.low_squared
        return first_sq*hi.numerator*lo.denominator < second_sq*lo.numerator*hi.denominator


MASKS = {
    mask.name: mask for mask in (
        Mask("L1", 1, 0, 0, Fraction(1), Fraction(2)),
        Mask("3-4", 3, 4, 0, Fraction(8, 9), Fraction(10, 9)),
        Mask("5-7", 5, 7, 0, Fraction(49, 50), Fraction(29, 25)),
        Mask("5-7-11", 5, 7, 11, Fraction(121, 125), Fraction(26, 25)),
    )
}


def transform(width, height, sources, mask):
    if width < 1 or height < 1 or not sources:
        raise ValueError("positive grid dimensions and at least one source required")
    distance = [math.inf] * (width*height)
    queue = []
    for x, y in set(sources):
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"source ({x},{y}) outside grid {width}x{height}")
        i = y*width + x
        distance[i] = 0
        heapq.heappush(queue, (0, i))
    steps = mask.steps()
    edge_checks = 0
    while queue:
        cost, i = heapq.heappop(queue)
        if cost != distance[i]:
            continue
        y, x = divmod(i, width)
        for dx, dy, weight in steps:
            nx, ny = x+dx, y+dy
            if 0 <= nx < width and 0 <= ny < height:
                edge_checks += 1
                j = ny*width + nx
                candidate = cost + weight
                if candidate < distance[j]:
                    distance[j] = candidate
                    heapq.heappush(queue, (candidate, j))
    return distance, edge_checks
