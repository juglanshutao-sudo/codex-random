"""Compute attainable loss-count extremes along a continuous Hamilton trajectory."""
import argparse
from collections import Counter
from itertools import product
import json
from math import gcd

from seat import hamilton, loses, populations, skew


def path_bounds(population, first, last, witnesses=False):
    # At a given house every history ending in the same allocation has
    # exactly the same legal successors. Only the two extremal costs matter.
    states = {v: (0, 0) for v in hamilton(population, first)}
    ancestry = []
    loose = [0, 0]
    for house in range(first + 1, last + 2):
        successors = {}
        links = {}
        step_costs = set()
        for nxt in hamilton(population, house):
            costs = [(int(loses(prev, nxt)), lo, hi, prev)
                     for prev, (lo, hi) in states.items()]
            low, a = min((lo + cost, prev) for cost, lo, hi, prev in costs)
            high, b = max((hi + cost, prev) for cost, lo, hi, prev in costs)
            successors[nxt] = (low, high)
            links[nxt] = (a, b)
            step_costs.update(cost for cost, *_ in costs)
        loose[0] += min(step_costs)
        loose[1] += max(step_costs)
        if witnesses:
            ancestry.append(links)
        states = successors
    bounds = min(s[0] for s in states.values()), max(s[1] for s in states.values())
    result = {"population": population, "starting_houses": [first, last],
              "local_outer_bounds": loose, "attainable": bounds}
    if witnesses:
        paths = []
        for i, value in enumerate(bounds):
            current = next(v for v, s in states.items() if s[i] == value)
            path = [current]
            for links in reversed(ancestry):
                current = links[current][i]
                path.append(current)
            paths.append(list(reversed(path)))
        result["witnesses"] = paths
    return result


def atlas(max_total, last):
    bands = {b: Counter() for b in ("low", "middle", "high")}
    example = None
    for total in range(3, max_total + 1):
        for k in (3, 4):
            for p in populations(total, k):
                if gcd(*p) != 1:
                    continue
                r = path_bounds(p, 1, last)
                lo, hi = r["attainable"]
                outer_lo, outer_hi = r["local_outer_bounds"]
                band = bands[skew(p)]
                band.update(vectors=1, steps=last, attainable_low=lo, attainable_high=hi,
                            outer_low=outer_lo, outer_high=outer_hi,
                            tighter_vectors=int(lo > outer_lo or hi < outer_hi))
                if example is None and (lo > outer_lo or hi < outer_hi):
                    example = path_bounds(p, 1, last, witnesses=True)
    return {"max_total": max_total, "starting_houses": [1, last], "groups": [3, 4],
            "bands": bands, "first_strict_tightening": example}


def certify():
    cases = 0
    for total in range(3, 16):
        for p in populations(total, 3):
            for first in (1, 3, 5):
                allocations = [hamilton(p, h) for h in range(first, first + 5)]
                costs = [sum(loses(a,b) for a,b in zip(path,path[1:])) for path in product(*allocations)]
                result = path_bounds(p, first, first+3, True)
                assert result["attainable"] == (min(costs), max(costs))
                for value, path in zip(result["attainable"], result["witnesses"]):
                    assert all(a in allowed for a,allowed in zip(path, allocations))
                    assert sum(loses(a,b) for a,b in zip(path,path[1:])) == value
                cases += 1
    return {"exhaustive_short_trajectories_checked": cases}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    show = sub.add_parser("show")
    show.add_argument("population", nargs="+", type=int)
    show.add_argument("--first", type=int, default=1)
    show.add_argument("--last", type=int, default=30)
    grid = sub.add_parser("atlas")
    grid.add_argument("--max-total", type=int, default=32)
    grid.add_argument("--last", type=int, default=30)
    sub.add_parser("verify")
    args = p.parse_args()
    if args.cmd == "show":
        if min(args.population) < 1 or not 1 <= args.first <= args.last:
            p.error("Require positive populations and 1 <= first <= last.")
        result = path_bounds(args.population, args.first, args.last, witnesses=True)
    elif args.cmd == "atlas":
        if args.max_total < 4 or args.last < 1:
            p.error("Require max-total >= 4 and last >= 1.")
        result = atlas(args.max_total, args.last)
    else:
        result = certify()
    print(json.dumps(result, indent=2))
