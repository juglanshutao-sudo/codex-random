"""Exact identified intervals for integrated, range- and slew-limited rates."""
import argparse
import csv
import json
import sys
from contextlib import nullcontext
from fractions import Fraction as Q
from itertools import pairwise


def upper_curve(t0, a, t1, b, cap, slew):
    """Vertices of the cap-clipped tent joining the two exact observations."""
    points = [(t0, a)]
    if slew:
        peak_t = (t0 + t1 + (b - a) / slew) / 2
        peak = a + slew * (peak_t - t0)
        if peak <= cap:
            interior = [(peak_t, peak)]
        else:
            interior = [(t0 + (cap - a) / slew, cap), (t1 - (cap - b) / slew, cap)]
        points.extend((t, y) for t, y in interior if t0 < t < t1)
    return points + [(t1, b)]


def area(points):
    return sum((t1 - t0) * (a + b) / 2 for (t0, a), (t1, b) in pairwise(points))


def solve(samples, floor, ceiling, slew):
    """Accept exact rationals (or decimals as strings), return Fraction-valued evidence."""
    floor, ceiling, slew = map(Q, (floor, ceiling, slew))
    if floor > ceiling:
        raise ValueError("floor must be at most ceiling")
    if slew < 0:
        raise ValueError("slew must be nonnegative")
    samples = [(Q(t), Q(y)) for t, y in samples]
    if len(samples) < 2:
        raise ValueError("at least two observations required")
    for i, (_, y) in enumerate(samples, 1):
        if not floor <= y <= ceiling:
            raise ValueError(f"observation {i} outside stated range")
    gaps = []
    for i, ((t0, a), (t1, b)) in enumerate(pairwise(samples), 1):
        if t1 <= t0:
            raise ValueError(f"gap {i}: times must be strictly increasing")
        if abs(b - a) > slew * (t1 - t0):
            raise ValueError(f"gap {i}: endpoint change exceeds slew limit")
        upper = upper_curve(t0, a, t1, b, ceiling, slew)
        lower = [(t, -y) for t, y in upper_curve(t0, -a, t1, -b, -floor, slew)]
        lo, hi = area(lower), area(upper)
        gaps.append(dict(start=t0, end=t1, lower=lo, upper=hi, width=hi-lo,
                         lower_curve=lower, upper_curve=upper))
    lo = sum(gap["lower"] for gap in gaps)
    hi = sum(gap["upper"] for gap in gaps)
    return dict(lower=lo, upper=hi, midpoint=(lo+hi)/2, width=hi-lo,
                worst_absolute_error=(hi-lo)/2, gaps=gaps)


def midpoint_prospect(gap, floor, ceiling, slew):
    """Worst posterior width among every possible reading at a gap's time midpoint."""
    start, a = gap["upper_curve"][0]
    end, b = gap["upper_curve"][-1]
    t = (start + end) / 2
    reach = slew * (t - start)
    left = max(floor, a - reach, b - reach)
    right = min(ceiling, a + reach, b + reach)

    # The derivative of posterior width, multiplied by positive slew. Each
    # term changes its linear expression only when one of its caps activates.
    def derivative(y):
        return sum(endpoint - y
                   - max(0, (endpoint + y + reach) / 2 - ceiling)
                   + max(0, floor - (endpoint + y - reach) / 2)
                   for endpoint in (a, b))

    worst_y = left
    if left < right and derivative(left) > 0:
        knots = {left, right}
        for endpoint in (a, b):
            for value in (2*ceiling - endpoint - reach, 2*floor - endpoint + reach):
                if left < value < right:
                    knots.add(value)
        worst_y = right
        for u, v in pairwise(sorted(knots)):
            du, dv = derivative(u), derivative(v)
            if dv <= 0:
                worst_y = u + (v - u)*du/(du - dv)
                break
    after = solve([(start, a), (t, worst_y), (end, b)], floor, ceiling, slew)["width"]
    return dict(time=t, feasible_rate=[left, right], worst_rate=worst_y,
                worst_width=after, guaranteed_gain=gap["width"]-after)


def budget_plan(data, floor, ceiling, slew, budget):
    """Minimum number of distinct, equally priced original-gap midpoint reads."""
    if budget < 0:
        raise ValueError("width budget must be nonnegative")
    prospects = [midpoint_prospect(gap, floor, ceiling, slew) for gap in data["gaps"]]
    prospects.sort(key=lambda item: -item["guaranteed_gain"])
    remaining = data["width"]
    selected = []
    for candidate in prospects:
        if remaining <= budget or candidate["guaranteed_gain"] == 0:
            break
        selected.append(candidate["time"])
        remaining -= candidate["guaranteed_gain"]
    if remaining > budget:
        status = "unachievable"
    elif selected:
        status = "achievable"
    else:
        status = "already_met"
    return dict(width_budget=budget, status=status, selected_midpoints=selected,
                worst_remaining_width=remaining, candidates=prospects)


def read_csv(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, []) != ["time", "rate"]:
        raise ValueError("expected CSV header time,rate")
    samples = []
    for values in rows:
        try:
            t, y = values
            samples.append((Q(t), Q(y)))
        except (ValueError, ZeroDivisionError):
            raise ValueError(f"row {rows.line_num}: expected two finite rational numbers") from None
    return samples


def rational_argument(value):
    try:
        return Q(value)
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("expected a finite rational number") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="CSV file with header time,rate or - for stdin")
    parser.add_argument("--floor", required=True, type=rational_argument, help="minimum allowed rate")
    parser.add_argument("--ceiling", required=True, type=rational_argument, help="maximum allowed rate")
    parser.add_argument("--slew", required=True, type=rational_argument, help="maximum change in rate per time unit")
    parser.add_argument("--width-budget", type=rational_argument,
                        help="plan at most one exact time-midpoint read per gap to meet this width")
    args = parser.parse_args()
    try:
        source = nullcontext(sys.stdin) if args.csv == "-" else open(args.csv, newline="", encoding="utf-8-sig")
        with source as stream:
            data = solve(read_csv(stream), args.floor, args.ceiling, args.slew)
        if args.width_budget is not None:
            data["plan"] = budget_plan(data, args.floor, args.ceiling, args.slew, args.width_budget)
        print(json.dumps(data, default=str, ensure_ascii=False, indent=2))
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
