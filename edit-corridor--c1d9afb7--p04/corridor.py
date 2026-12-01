"""Unit-cost global edit distance with transparent work and workspace counters."""
import argparse
from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class Run:
    distance: int | None
    cells: int
    peak_slots: int


def _orient(left: str, right: str) -> tuple[str, str]:
    if not isinstance(left, str) or not isinstance(right, str):
        raise TypeError("both inputs must be str")
    return (left, right) if len(left) >= len(right) else (right, left)


def full(left: str, right: str) -> Run:
    """Compute every interior DP cell, retaining adjacent rows only."""
    rows, columns = _orient(left, right)
    width = len(columns) + 1
    if width == 1:
        return Run(len(rows), 0, 0)
    previous = list(range(width))
    cells = peak = 0
    for i, symbol in enumerate(rows, start=1):
        current = [0] * width
        peak = max(peak, len(previous) + len(current))
        current[0] = i
        for j in range(1, width):
            current[j] = min(previous[j] + 1, current[j-1] + 1,
                             previous[j-1] + (symbol != columns[j-1]))
        cells += width - 1
        previous = current
    return Run(previous[-1], cells, peak)


def band(left: str, right: str, k: int) -> Run:
    """Return the exact distance if <= k, else None. Count each evaluated cell."""
    if type(k) is not int or k < 0:
        raise ValueError("threshold must be a nonnegative integer")
    rows, columns = _orient(left, right)
    m, n = len(rows), len(columns)
    if m - n > k:
        return Run(None, 0, 0)
    if n == 0:
        return Run(m, 0, 0)
    unreachable = k + 1
    previous_low = 0
    previous = list(range(min(n, k) + 1))
    cells = peak = 0
    for i, symbol in enumerate(rows, start=1):
        low, high = max(0, i - k), min(n, i + k)
        current = [unreachable] * (high - low + 1)
        peak = max(peak, len(previous) + len(current))
        if low == 0:
            current[0] = i
        start = max(1, low)
        for j in range(start, high + 1):
            here = j - low
            above = j - previous_low
            remove = previous[above] + 1 if 0 <= above < len(previous) else unreachable
            insert = current[here-1] + 1 if here else unreachable
            # (i-1, j-1) is on the same admitted diagonal as (i, j).
            replace = previous[above-1] + (symbol != columns[j-1])
            current[here] = min(remove, insert, replace, unreachable)
        cells += high + 1 - start
        previous, previous_low = current, low
    cost = previous[n - previous_low]
    return Run(cost if cost <= k else None, cells, peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("-k", "--threshold", required=True, type=int)
    parser.add_argument("--compare", action="store_true", help="also run the quadratic full baseline")
    args = parser.parse_args()
    if args.threshold < 0:
        parser.error("threshold must be nonnegative")
    answer = {"threshold": args.threshold, "band": asdict(band(args.left, args.right, args.threshold))}
    if args.compare:
        answer["full"] = asdict(full(args.left, args.right))
    print(json.dumps(answer, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
