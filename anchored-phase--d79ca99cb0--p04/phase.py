"""Certify the integer branches of a bounded-error wrapped angle record."""
import argparse
import json
from pathlib import Path
import sys


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    for name in ("period", "speed", "error"):
        if type(data.get(name)) is not int:
            raise ValueError(f"{name} must be an integer")
    p, v, e = (data[key] for key in ("period", "speed", "error"))
    if p <= 0 or v < 0 or not 0 <= 2 * e < p:
        raise ValueError("require period > 0, speed >= 0 and 0 <= 2*error < period")
    for name in ("times", "wrapped"):
        values = data.get(name)
        if not isinstance(values, list) or not values or any(type(x) is not int for x in values):
            raise ValueError(f"{name} must be a nonempty integer array")
    t, y = data["times"], data["wrapped"]
    if len(t) != len(y) or any(a >= b for a, b in zip(t, t[1:])):
        raise ValueError("times must increase strictly and match wrapped length")
    if any(not 0 <= x < p for x in y):
        raise ValueError("wrapped values must be in [0,period)")
    pairs = data.get("anchors")
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("at least one absolute anchor is required")
    anchors = {}
    for row in pairs:
        if (not isinstance(row, (list, tuple)) or len(row) != 2 or
                any(type(x) is not int for x in row)):
            raise ValueError("each anchor is [sample index, absolute angle]")
        i, angle = row
        if not 0 <= i < len(t) or i in anchors:
            raise ValueError("anchor indices must be valid and distinct")
        anchors[i] = angle
    return p, v, e, t, y, anchors


def nearest_label(target, wrapped, period, old_label):
    lower = (target - wrapped) // period
    return min((lower, lower + 1),
               key=lambda k: (abs(wrapped + period * k - target), abs(k - old_label)))


def greedy(data):
    """Local nearest lift, using absolute anchors when encountered."""
    p, _, _, _, y, anchors = validate(data)
    pivot = min(anchors)
    labels = [0] * len(y)
    labels[pivot] = nearest_label(anchors[pivot], y[pivot], p, 0)
    for order, step in [(range(pivot - 1, -1, -1), -1), (range(pivot + 1, len(y)), 1)]:
        for i in order:
            previous = i - step
            target = anchors.get(i, y[previous] + labels[previous] * p)
            labels[i] = nearest_label(target, y[i], p, labels[previous])
    return labels


def intersect(left, right):
    """Intersect two sorted unions of closed intervals."""
    i = j = 0
    answer = []
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        lo, hi = max(a, c), min(b, d)
        if lo <= hi:
            answer.append((lo, hi))
        if b <= d:
            i += 1
        if d <= b:
            j += 1
    return answer


def expand(intervals, reach):
    answer = []
    for a, b in intervals:
        lo, hi = a - reach, b + reach
        if answer and lo <= answer[-1][1]:
            answer[-1] = (answer[-1][0], max(hi, answer[-1][1]))
        else:
            answer.append((lo, hi))
    return answer


def allowed_bands(i, p, v, e, t, y, anchors):
    # Every valid angle must be in the speed cone of every anchor.
    low = max(x - v * abs(t[i] - t[j]) for j, x in anchors.items())
    high = min(x + v * abs(t[i] - t[j]) for j, x in anchors.items())
    if low > high:
        return []
    first = -((y[i] + e - low) // p)
    last = (high + e - y[i]) // p
    return [(max(low, y[i] + k * p - e), min(high, y[i] + k * p + e))
            for k in range(first, last + 1)]


def witness(i, angle, forward, feasible, t, v, y, p, e):
    x = [angle] * len(t)
    for order, step, ranges in [
            (range(i - 1, -1, -1), -1, forward),
            (range(i + 1, len(t)), 1, feasible)]:
        for j in order:
            previous = j - step
            radius = v * abs(t[j] - t[previous])
            compatible = intersect(ranges[j], [(x[previous] - radius, x[previous] + radius)])
            x[j] = compatible[0][0]
    labels = [(value - wrapped + e) // p for value, wrapped in zip(x, y)]
    return {"angle": x, "labels": labels}


def solve(data):
    p, v, e, t, y, anchors = validate(data)
    n = len(t)
    forward = []
    for i in range(n):
        bands = allowed_bands(i, p, v, e, t, y, anchors)
        if i:
            bands = intersect(bands, expand(forward[-1], v * (t[i] - t[i - 1])))
        if not bands:
            return {"status": "infeasible", "empty_at_index": i,
                    "labels": [[] for _ in t], "feasible_angles": [[] for _ in t],
                    "witnesses": []}
        forward.append(bands)
    feasible = [None] * n
    feasible[-1] = forward[-1]
    for i in range(n - 2, -1, -1):
        feasible[i] = intersect(forward[i], expand(feasible[i + 1], v * (t[i + 1] - t[i])))
    choices = []
    for i, ranges in enumerate(feasible):
        by_label = {}
        for lo, _ in ranges:
            by_label.setdefault((lo - y[i] + e) // p, lo)
        choices.append(by_label)
    split = next((i for i, options in enumerate(choices) if len(options) > 1), None)
    pivot = 0 if split is None else split
    angles = list(choices[pivot].values())
    if len(angles) > 1:
        angles = [angles[0], angles[-1]]
    return {"status": "unique" if split is None else "ambiguous", "split_index": split,
            "labels": [list(options) for options in choices],
            "feasible_angles": [[list(pair) for pair in ranges] for ranges in feasible],
            "witnesses": [witness(pivot, x, forward, feasible, t, v, y, p, e) for x in angles]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="JSON observation record")
    parser.add_argument("--greedy", action="store_true", help="also report the local baseline")
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8"))
        result = solve(data)
        if args.greedy:
            result["greedy_labels"] = greedy(data)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"phase: {exc}\n")


if __name__ == "__main__":
    main()
