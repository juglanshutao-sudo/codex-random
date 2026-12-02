"""Fixed-budget piecewise-constant least squares on integer samples."""
import argparse
import heapq
import json
import math
import sys
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Fit:
    ends: tuple[int, ...]  # exclusive ends, including n
    sse: Fraction
    candidates: int


class IntervalCost:
    def __init__(self, values):
        self.total = [0]
        self.squares = [0]
        self.scale = 1
        for length, x in enumerate(values, 1):
            self.total.append(self.total[-1] + x)
            self.squares.append(self.squares[-1] + x * x)
            self.scale = math.lcm(self.scale, length)
        self.multiplier = [0] + [self.scale // i for i in range(1, len(self.total))]

    def __call__(self, start, end):
        count = end - start
        total = self.total[end] - self.total[start]
        squares = self.squares[end] - self.squares[start]
        return (count * squares - total * total) * self.multiplier[count]


def _exact(cost, n, pieces):
    # Layer one may end early only when room remains for other pieces.
    previous = {end: cost(0, end) for end in range(1, n - pieces + 2)}
    parents = {}
    candidates = 0
    for layer in range(2, pieces + 1):
        current = {}
        ends = (n,) if layer == pieces else range(layer, n - pieces + layer + 1)
        for end in ends:
            options = range(layer - 1, end)
            best, start = min((previous[j] + cost(j, end), j) for j in options)
            current[end] = best
            parents[layer, end] = start
            candidates += len(options)
        previous = current
    reverse_ends = [n]
    for layer in range(pieces, 1, -1):
        reverse_ends.append(parents[layer, reverse_ends[-1]])
    return Fit(tuple(reversed(reverse_ends)), Fraction(previous[n], cost.scale), candidates)


def _greedy(cost, n, pieces):
    heap = []
    candidates = 0

    def offer(start, end):
        nonlocal candidates
        if end - start < 2:
            return
        options = range(start + 1, end)
        children, cut = min((cost(start, j) + cost(j, end), j) for j in options)
        heapq.heappush(heap, (children - cost(start, end), cut, start, end))
        candidates += len(options)

    ends = [n]
    if pieces > 1:
        offer(0, n)
    while len(ends) < pieces:
        _, cut, start, end = heapq.heappop(heap)
        ends.append(cut)
        if len(ends) < pieces:
            offer(start, cut)
            offer(cut, end)
    ends.sort()
    score = sum(cost(s, e) for s, e in zip([0] + ends[:-1], ends))
    return Fit(tuple(ends), Fraction(score, cost.scale), candidates)


def _refine(cost, n, pieces):
    initial = _greedy(cost, n, pieces)
    ends = list(initial.ends)
    candidates = initial.candidates
    changed = True
    while changed:
        changed = False
        for index in range(pieces - 1):
            left = 0 if index == 0 else ends[index - 1]
            current, right = ends[index], ends[index + 1]
            cut_cost = cost(left, current) + cost(current, right)
            best = current
            for split in range(left + 1, right):
                if split == current:
                    continue
                candidates += 1
                trial = cost(left, split) + cost(split, right)
                if trial < cut_cost:
                    cut_cost, best = trial, split
            if best != current:
                ends[index] = best
                changed = True
    objective = sum(cost(a, b) for a, b in zip([0] + ends[:-1], ends))
    return Fit(tuple(ends), Fraction(objective, cost.scale), candidates)


def solve(values, pieces, method):
    if not isinstance(values, (list, tuple)) or not values or any(type(v) is not int for v in values):
        raise ValueError('samples must be a nonempty sequence of integers')
    if type(pieces) is not int or not 1 <= pieces <= len(values):
        raise ValueError('require 1 <= pieces <= sample count')
    methods = {'exact': _exact, 'greedy': _greedy, 'refine': _refine}
    if method not in methods:
        raise ValueError('method must be exact, greedy or refine')
    cost = IntervalCost(values)
    return methods[method](cost, len(values), pieces)


def describe(values, fit):
    start = 0
    segments = []
    for end in fit.ends:
        segments.append(dict(start=start, end=end, mean=str(Fraction(sum(values[start:end]), end - start))))
        start = end
    return dict(segments=segments, sse=str(fit.sse), candidates=fit.candidates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help='JSON integer array, or - for stdin')
    parser.add_argument('-k', '--pieces', required=True, type=int)
    parser.add_argument('--method', choices=('exact', 'greedy', 'refine', 'both'), default='both')
    args = parser.parse_args()
    try:
        if args.file == '-':
            values = json.load(sys.stdin)
        else:
            with open(args.file, encoding='utf8') as source:
                values = json.load(source)
        methods = ('exact', 'greedy') if args.method == 'both' else (args.method,)
        results = {name: describe(values, solve(values, args.pieces, name)) for name in methods}
    except (OSError, ValueError) as error:
        parser.exit(2, f'input error: {error}\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
