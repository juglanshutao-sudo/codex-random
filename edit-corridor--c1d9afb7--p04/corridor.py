"""Unit-cost global edit distance with transparent work and workspace counters."""
import argparse
from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class Run:
    distance: int | None
    cells: int
    peak_slots: int


@dataclass(frozen=True)
class FrontierRun(Run):
    rows: int
    witness_checks: int
    scan_slots: int
    stop: str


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
    sample = _band(left, right, k, early=False)
    return Run(sample.distance, sample.cells, sample.peak_slots)


def frontier(left: str, right: str, k: int) -> FrontierRun:
    """Stop when no vertex in an entire completed row can still lead to acceptance."""
    return _band(left, right, k, early=True)


def _band(left: str, right: str, k: int, *, early: bool) -> FrontierRun:
    if type(k) is not int or k < 0:
        raise ValueError("threshold must be a nonnegative integer")
    rows, columns = _orient(left, right)
    m, n = len(rows), len(columns)
    if m - n > k:
        return FrontierRun(None, 0, 0, 0, 0, 0, "gap")
    if n == 0:
        return FrontierRun(m, 0, 0, 0, 0, 0, "empty")
    unreachable = k + 1
    previous_low = 0
    previous = list(range(min(n, k) + 1))
    cells = peak = witness_checks = scan_slots = 0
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
        # Every accepting path must cross this row at cost <= k.
        # At the final row we already have the endpoint; no row scan is needed.
        if early and i < m:
            witness_checks += 1
            # This column is in the stripe since m - n <= k.
            if current[min(i, n) - low] > k:
                scan_slots += len(current)
                if min(current) > k:
                    return FrontierRun(None, cells, peak, i, witness_checks, scan_slots, "frontier")
        previous, previous_low = current, low
    cost = previous[n - previous_low]
    return FrontierRun(cost if cost <= k else None, cells, peak, m, witness_checks, scan_slots, "end")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("-k", "--threshold", required=True, type=int)
    parser.add_argument("--method", choices=("band", "frontier"), default="band",
                        help="select fixed stripe or exact row-minimum early abandonment")
    parser.add_argument("--compare", action="store_true", help="also run the quadratic full baseline")
    args = parser.parse_args()
    if args.threshold < 0:
        parser.error("threshold must be nonnegative")
    method = frontier if args.method == "frontier" else band
    answer = {"threshold": args.threshold, args.method: asdict(method(args.left, args.right, args.threshold))}
    if args.compare:
        answer["full"] = asdict(full(args.left, args.right))
    print(json.dumps(answer, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
