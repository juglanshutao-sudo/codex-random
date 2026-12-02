"""Exact fixed-total rounding diagnostics for finite rational quotas."""
import argparse
from collections import defaultdict
from fractions import Fraction
from itertools import accumulate
import json
from math import ceil, floor
from pathlib import Path
import sys

F = Fraction


def load_rows(path):
    """Read JSON decimals exactly; labels are the stable keys across reorderings."""
    data = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=F)
    if not isinstance(data, list) or not data:
        raise ValueError("expected a nonempty JSON array of rows")
    rows = []
    seen = set()
    for n, row in enumerate(data, 1):
        if not isinstance(row, dict):
            raise ValueError(f"row {n}: expected an object")
        label = row.get("id")
        group = row.get("group")
        value = row.get("quota")
        if not isinstance(label, str) or not label.strip() or label in seen:
            raise ValueError(f"row {n}: id must be unique, nonempty text")
        if not isinstance(group, str) or not group.strip():
            raise ValueError(f"row {n}: group must be nonempty text")
        if isinstance(value, bool) or not isinstance(value, (str, F, int)):
            raise ValueError(f"row {n}: expected a finite rational quota")
        try:
            quota = F(value)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"row {n}: invalid rational quota") from exc
        if quota < 0:
            raise ValueError(f"row {n}: quota must be nonnegative")
        seen.add(label)
        rows.append((label, group, quota))
    if sum(row[2] for row in rows).denominator != 1:
        raise ValueError("the quota total must be an integer")
    return rows


def largest_remainder(quotas):
    counts = [floor(q) for q in quotas]
    take = int(sum(quotas)) - sum(counts)
    priority = sorted(range(len(quotas)), key=lambda i: counts[i] - quotas[i])
    for i in priority[:take]:
        counts[i] += 1
    return counts


def allocate(cumulative, phase):
    """Count k + phase in each half-open input interval, including its left edge."""
    boundaries = [ceil(x - phase) for x in cumulative]
    return [right - left for left, right in zip(boundaries, boundaries[1:])]


def phase_cells(cumulative):
    cuts = sorted({F(0), F(1), *(x % 1 for x in cumulative)})
    for left, right in zip(cuts, cuts[1:]):
        yield left, right, allocate(cumulative, left)


def fraction_map(mapping):
    return {str(k): str(v) for k, v in sorted(mapping.items())}


def analyze(rows, group, include_cells=False):
    quotas = [row[2] for row in rows]
    selected = [i for i, row in enumerate(rows) if row[1] == group]
    if not selected:
        raise ValueError(f"group {group!r} has no rows")
    target = sum(quotas[i] for i in selected)
    baseline = largest_remainder(quotas)
    total = int(sum(quotas))
    cumulative = list(accumulate(quotas, initial=F(0)))
    means = [F(0)] * len(rows)
    adjacent_products = [F(0)] * (len(rows) - 1)
    distribution = defaultdict(F)
    cells = []
    loss = F(0)
    count = 0
    for left, right, allocation in phase_cells(cumulative):
        count += 1
        mass = right - left
        if sum(allocation) != total:
            raise ArithmeticError("conservation failure")
        group_count = sum(allocation[i] for i in selected)
        distribution[group_count] += mass
        for i, value in enumerate(allocation):
            means[i] += mass * value
            loss += mass * (value - quotas[i]) ** 2
            if i:
                adjacent_products[i - 1] += mass * value * allocation[i - 1]
        if include_cells:
            cells.append(dict(left=str(left), right=str(right),
                              allocation=allocation, group_count=group_count))
    group_mean = sum(k * p for k, p in distribution.items())
    group_variance = sum((k - group_mean) ** 2 * p for k, p in distribution.items())
    report = {
        "schema": 1, "method": "exact-phase-cells", "phase_intervals": count,
        "total": total, "group": group, "group_quota": str(target),
        "row_order": [r[0] for r in rows],
        "largest_remainder": {
            "allocation": baseline, "bias": [str(x - q) for x, q in zip(baseline, quotas)],
            "sum_squared_error": str(sum((x-q)**2 for x, q in zip(baseline, quotas))),
            "group_error": str(sum(baseline[i] for i in selected) - target),
        },
        "systematic": {
            "bias": [str(m-q) for m, q in zip(means, quotas)],
            "mean_sum_squared_error": str(loss),
            "adjacent_covariance": [str(v - means[i]*means[i+1])
                                    for i, v in enumerate(adjacent_products)],
            "group_distribution": fraction_map(distribution),
            "group_mean": str(group_mean), "group_variance": str(group_variance),
        },
    }
    if include_cells:
        report["cells"] = cells
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help='JSON array of {"id", "group", "quota"} rows')
    parser.add_argument("--group", required=True, help="group label to track")
    parser.add_argument("--cells", action="store_true", help="include every allocation witness")
    args = parser.parse_args(argv)
    try:
        report = analyze(load_rows(args.input), args.group, args.cells)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"mass-round: {exc}\n")
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
