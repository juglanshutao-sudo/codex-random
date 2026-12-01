"""Compare damage-rectangle partitions, using half-open integer coordinates."""
import argparse
import json
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

MAX_RECTS = 12


def checked_rect(r):
    if (not isinstance(r, (tuple, list)) or len(r) != 4
            or any(type(v) is not int for v in r)):
        raise ValueError("expected a rectangle [left, top, right, bottom] of integers")
    if r[2] <= r[0] or r[3] <= r[1]:
        raise ValueError("rectangle must have positive width and height")
    return tuple(r)


def area(rect):
    return (rect[2] - rect[0]) * (rect[3] - rect[1])


def enclosing(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def union_area(rects):
    """Sweep x slabs and measure the union of active y intervals in each."""
    edges = sorted({e for r in rects for e in (r[0], r[2])})
    total = 0
    for x0, x1 in zip(edges, edges[1:]):
        spans = sorted((r[1], r[3]) for r in rects if r[0] <= x0 < r[2])
        end = None
        for y0, y1 in spans:
            start = y0 if end is None else max(end, y0)
            total += (x1 - x0) * max(0, y1 - start)
            end = y1 if end is None else max(y1, end)
    return total


def indices(mask):
    return tuple(i for i in range(mask.bit_length()) if mask & (1 << i))


class Frame:
    def __init__(self, rects):
        if len(rects) > MAX_RECTS:
            raise ValueError(f"exact comparison supports at most {MAX_RECTS} rectangles per frame")
        self.rects = tuple(checked_rect(r) for r in rects)
        size = 1 << len(self.rects)
        self.boxes = [None] * size
        self.areas = [0] * size
        for mask in range(1, size):
            bit = mask & -mask
            r = self.rects[bit.bit_length() - 1]
            rest = mask ^ bit
            self.boxes[mask] = enclosing(r, self.boxes[rest]) if rest else r
            self.areas[mask] = area(self.boxes[mask])
        self.dirty = union_area(self.rects)
        self._frontier = None

    def frontier(self):
        """For each region count, find a partition of minimum fill."""
        if self._frontier is not None:
            return self._frontier
        # Each entry is a pair (minimum area, first group mask).
        size = len(self.boxes)
        dp = [{0: (0, 0)}] + [{} for _ in range(size - 1)]
        for mask in range(1, size):
            anchor = mask & -mask
            optional = mask ^ anchor
            subset = optional
            while True:
                first = subset | anchor
                for k, (rest_area, _) in dp[mask ^ first].items():
                    candidate = (self.areas[first] + rest_area, first)
                    if k + 1 not in dp[mask] or candidate < dp[mask][k + 1]:
                        dp[mask][k + 1] = candidate
                if subset == 0:
                    break
                subset = (subset - 1) & optional
        result = {}
        for k in dp[-1]:
            remaining, left = size - 1, k
            groups = []
            while remaining:
                first = dp[remaining][left][1]
                groups.append(indices(first))
                remaining ^= first
                left -= 1
            result[k] = tuple(groups)
        self._frontier = result
        return result

    def greedy(self, penalty):
        masks = [1 << i for i in range(len(self.rects))]
        while len(masks) >= 2:
            def gain(pair):
                a, b = pair
                return penalty + self.areas[a] + self.areas[b] - self.areas[a | b]

            # Masks are listed by their smallest member, equivalent to group
            # tuple ordering because the groups are disjoint.
            pair = max(combinations(masks, 2), key=gain)
            if gain(pair) <= 0:
                break
            a, b = pair
            masks.remove(b)
            masks[masks.index(a)] = a | b
        return tuple(indices(m) for m in masks)

    def total_fill(self, groups):
        return sum(self.areas[sum(1 << i for i in g)] for g in groups)

    def describe(self, groups, penalty):
        boxes = [self.boxes[sum(1 << i for i in g)] for g in groups]
        pixels = sum(map(area, boxes))
        covered = union_area(boxes)
        return dict(groups=[list(g) for g in groups], boxes=boxes, regions=len(groups),
                    dirty_pixels=self.dirty, fill_pixels=pixels,
                    clean_pixels=covered-self.dirty, repeat_pixels=pixels-covered,
                    cost=pixels + penalty * len(groups))

    def compare(self, penalty):
        if type(penalty) is not int or penalty < 0:
            raise ValueError("penalty must be a nonnegative integer")
        all_indices = tuple(range(len(self.rects)))
        candidates = self.frontier().values()
        exact = min(candidates, key=lambda g: (self.total_fill(g) + penalty * len(g), len(g)))
        plans = dict(separate=tuple((i,) for i in all_indices),
                     bounds=(all_indices,) if all_indices else (),
                     greedy=self.greedy(penalty), exact=exact)
        return {name: self.describe(groups, penalty) for name, groups in plans.items()}


def intervals(frame):
    """Intersect each line's pairwise half-lines; exact ties prefer fewer regions."""
    fills = {k: frame.total_fill(g) for k, g in frame.frontier().items()}
    result = []
    for k, a in fills.items():
        low = max([Fraction(0)] + [Fraction(a-b, j-k) for j, b in fills.items() if j > k])
        uppers = [Fraction(b-a, k-j) for j, b in fills.items() if j < k]
        high = min(uppers, default=None)
        if high is None or low < high:
            result.append((low, dict(regions=k, fill_pixels=a, **{
                'from': str(low), 'until': None if high is None else str(high)})))
    return [r for _, r in sorted(result, key=lambda pair: pair[0])]


def parse_frames(data):
    if not isinstance(data, dict) or not isinstance(data.get('frames'), list):
        raise ValueError("expected an object with a frames array")
    seen = set()
    result = []
    for index, item in enumerate(data['frames']):
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id']:
            raise ValueError(f"frame {index}: expected a nonempty string id")
        name = item['id']
        if name in seen or not isinstance(item.get('rects'), list):
            raise ValueError(f"frame {name}: duplicate id or missing rects array")
        seen.add(name)
        result.append((name, Frame(item['rects'])))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help="JSON file containing frames, or - for standard input")
    parser.add_argument('--penalty', type=int, default=24, help="pixel-equivalent cost per region")
    parser.add_argument('--frontier', action='store_true', help="include exact cost crossover intervals")
    args = parser.parse_args()
    try:
        if args.penalty < 0:
            raise ValueError("penalty must be nonnegative")
        raw = sys.stdin.read() if args.input == '-' else Path(args.input).read_text(encoding='utf-8')
        results = []
        for name, frame in parse_frames(json.loads(raw)):
            item = dict(id=name, methods=frame.compare(args.penalty))
            if args.frontier:
                item['optimal_intervals'] = intervals(frame)
            results.append(item)
        print(json.dumps(dict(penalty=args.penalty, frames=results), indent=2, ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"damage: {exc}\n")


if __name__ == '__main__':
    main()
