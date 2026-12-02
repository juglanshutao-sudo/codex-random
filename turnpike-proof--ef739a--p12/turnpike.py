"""Exact reconstruction of integer rulers from unordered pairwise distances."""
import argparse
from collections import Counter
from itertools import combinations
import json
from math import isqrt
from pathlib import Path


def validate(values):
    if type(values) is not list or any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("the distance bag must be a JSON array of positive integers")
    return Counter(values)


def point_count(size):
    n = (1 + isqrt(1 + 8 * size)) // 2
    return n if n * (n - 1) // 2 == size else None


def canonical(points):
    return min(points, tuple(points[-1] - x for x in reversed(points)))


def reconstruct(values):
    full = validate(values)
    n = point_count(len(values))
    if not full:
        return [(0,)]
    if n is None:
        return []
    width = max(full)
    if full[width] != 1 or n > width + 1:
        return []
    start = (0, width)
    todo = [(start, full - Counter([width]))]
    visited = {start}
    solutions = set()
    while todo:
        placed, left = todo.pop()
        if not left:
            if len(placed) == n:
                solutions.add(canonical(placed))
            continue
        longest = max(left)
        for x in sorted({longest, width - longest}):
            if not 0 < x < width or x in placed:
                continue
            take = Counter(abs(x - p) for p in placed)
            if take <= left:
                child = tuple(sorted((*placed, x)))
                if child not in visited:
                    visited.add(child)
                    todo.append((child, left - take))
    return sorted(solutions)


def certificate(points):
    return {"points": list(points),
            "pairs": [[i, j, points[j] - points[i]]
                      for i, j in combinations(range(len(points)), 2)]}


def solve(values):
    return {"solutions": [certificate(p) for p in reconstruct(values)]}


def independent_solutions(values):
    """Enumerate increasing endpoint-compatible coordinates without largest-gap branching."""
    if not values:
        return {(0,)}
    counts = Counter(values)
    width = max(values)
    n = point_count(len(values))
    if n is None or counts[width] != 1:
        return set()
    choices = sorted(x for x in counts if x < width and width - x in counts)
    if n - 2 > len(choices):
        return set()
    results = set()
    todo = [((), 0, counts - Counter([width]))]
    while todo:
        inside, first_index, spare = todo.pop()
        need = n - 2 - len(inside)
        if need == 0:
            if not spare:
                points = (0, *inside, width)
                reflected = tuple(sorted(width - x for x in points))
                results.add(min(points, reflected))
            continue
        for index in range(first_index, len(choices) - need + 1):
            x = choices[index]
            costs = Counter([x, width - x, *(x - p for p in inside)])
            if costs <= spare:
                todo.append(((*inside, x), index + 1, spare - costs))
    return results


def verify(values, report):
    expected = validate(values)
    if type(report) is not dict or type(report.get("solutions")) is not list:
        raise ValueError("expected an object with a solutions array")
    found = set()
    n = point_count(len(values))
    for record in report["solutions"]:
        if type(record) is not dict:
            raise ValueError("expected a solution object")
        points = record.get("points")
        if (type(points) is not list or len(points) != n or not points
                or any(type(x) is not int for x in points)
                or points[0] != 0 or any(a >= b for a,b in zip(points,points[1:]))):
            raise ValueError("expected sorted, distinct, normalized integer coordinates")
        key = tuple(points)
        if key != canonical(key) or key in found:
            raise ValueError("duplicate or reflected representative")
        rows = record.get("pairs")
        if type(rows) is not list or len(rows) != len(values):
            raise ValueError("incorrect number of pair witnesses")
        used = set()
        observed = Counter()
        for row in rows:
            if type(row) is not list or len(row) != 3 or any(type(v) is not int for v in row):
                raise ValueError("expected [left index, right index, distance]")
            i, j, d = row
            if not 0 <= i < j < n or (i, j) in used or points[j] - points[i] != d:
                raise ValueError("invalid or duplicate pair witness")
            used.add((i, j))
            observed[d] += 1
        if observed != expected:
            raise ValueError("distances do not reproduce the requested bag")
        found.add(key)
    if found != independent_solutions(values):
        raise ValueError("solution list does not match independent complete enumeration")
    return {"verified": True, "canonical_solutions": len(found)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("solve", help="emit all canonical solutions and pair certificates")
    run.add_argument("bag", type=Path)
    check = sub.add_parser("verify", help="check each certificate and completeness")
    check.add_argument("bag", type=Path)
    check.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        values = json.loads(args.bag.read_text(encoding="utf8"))
        if args.action == "solve":
            result = solve(values)
        else:
            result = verify(values, json.loads(args.report.read_text(encoding="utf8")))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
