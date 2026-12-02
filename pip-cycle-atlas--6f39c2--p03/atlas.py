#!/usr/bin/env python3
"""Exact bottleneck spectra for triples of capped, equal-budget dice."""
import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
import sys

MAX_DICE = 320
MAX_PARAMETER = 40
SCHEMA = "pip-cycle-atlas/1"


def designs(sides, cap, total, distinct):
    """Generate in lexicographic order, pruning by smallest/largest possible sum."""
    dice = []
    def extend(prefix, lower, slots, left):
        if slots == 0:
            if left == 0:
                dice.append(prefix)
                if len(dice) > MAX_DICE:
                    raise ValueError(f"more than {MAX_DICE} feasible dice; narrow the budget or range")
            return
        gap = slots * (slots - 1) // 2 if distinct else 0
        if lower + (slots - 1 if distinct else 0) > cap:
            return
        if left < slots * lower + gap or left > slots * cap - gap:
            return
        for value in range(lower, min(cap, left // slots) + 1):
            extend(prefix + (value,), value + int(distinct), slots - 1, left - value)
    extend((), 1, sides, total)
    return dice


def outcomes(a, b):
    wins = sum(bisect_left(b, x) for x in a)
    losses = sum(len(b) - bisect_right(b, x) for x in a)
    return wins, len(a) * len(b) - wins - losses, losses


def margins(dice):
    matrix = [[0] * len(dice) for _ in dice]
    for i, j in combinations(range(len(dice)), 2):
        wins, _, losses = outcomes(dice[i], dice[j])
        matrix[i][j] = wins - losses
        matrix[j][i] = losses - wins
    return matrix


def threshold_cycles(outgoing, incoming):
    """Anchor each cycle at its smallest index, preserving its strict orientation."""
    count = 0
    witness = None
    for a, successors in enumerate(outgoing):
        larger = -1 << (a + 1)
        b_bits = successors & larger
        c_bits = incoming[a] & larger
        while b_bits:
            low = b_bits & -b_bits
            b = low.bit_length() - 1
            b_bits -= low
            choices = outgoing[b] & c_bits
            count += choices.bit_count()
            if choices and witness is None:
                witness = a, b, (choices & -choices).bit_length() - 1
    return count, witness


def spectrum(matrix):
    buckets = {}
    for i, row in enumerate(matrix):
        for j, delta in enumerate(row):
            if delta > 0:
                buckets.setdefault(delta, []).append((i, j))
    outgoing = [0] * len(matrix)
    incoming = [0] * len(matrix)
    hist = {}
    best = None
    previous = 0
    for weight in sorted(buckets, reverse=True):
        for a, b in buckets[weight]:
            outgoing[a] |= 1 << b
            incoming[b] |= 1 << a
        count, witness = threshold_cycles(outgoing, incoming)
        if count > previous:
            hist[str(weight)] = count - previous
            if best is None:
                best = witness
        previous = count
    return hist, best


def dual_check(dice, matrix, hist, sides, cap, total):
    if sides >= cap:
        return {"status": "outside-domain", "reason": "requires 0 < sides < cap"}
    if not dice:
        return {"status": "empty-domain", "reason": "no feasible die for this face count and pip budget"}
    dual_d = cap - sides
    dual_sum = cap * (cap + 1) // 2 - total
    duals = designs(dual_d, cap, dual_sum, True)
    universe = set(range(1, cap + 1))
    image = [tuple(sorted(universe.difference(die))) for die in dice]
    dual_index = {die: i for i, die in enumerate(duals)}
    if len(duals) != len(dice) or set(image) != set(duals):
        raise RuntimeError("complement domains differ")
    perm = [dual_index[x] for x in image]
    dual_matrix = margins(duals)
    errors = sum(matrix[i][j] != dual_matrix[perm[i]][perm[j]]
                 for i, j in combinations(range(len(dice)), 2))
    dual_hist, _ = spectrum(dual_matrix)
    if errors or hist != dual_hist:
        raise RuntimeError("complement failed to preserve the weighted graph")
    return {"status": "verified", "sides": dual_d, "sum": dual_sum,
            "feasible_dice": len(duals), "corresponding_pairs": comb(len(dice), 2),
            "edge_mismatches": errors, "cycle_histogram": dual_hist,
            "normalized_margin_multiplier": str(Fraction(sides**2, dual_d**2))}


def solve(sides, cap, total, distinct=False):
    if any(type(x) is not int for x in (sides, cap, total)) or type(distinct) is not bool:
        raise ValueError("sides, cap, sum must be integers; distinct must be boolean")
    if not (1 <= sides <= MAX_PARAMETER and 1 <= cap <= MAX_PARAMETER):
        raise ValueError(f"sides and cap must be in 1..{MAX_PARAMETER}")
    if total < 0:
        raise ValueError("sum must be nonnegative")
    dice = designs(sides, cap, total, distinct)
    matrix = margins(dice)
    hist, best = spectrum(matrix)
    strict = sum(hist.values())
    n = len(dice)
    mirrored = [i for i, die in enumerate(dice)
                if all(x + y == cap + 1 for x, y in zip(die, reversed(die)))]
    result = {"schema": SCHEMA, "parameters": {"sides": sides, "cap": cap,
              "total": total, "distinct": distinct}, "feasible_dice": n,
              "candidate_triples": comb(n, 3), "strict_cycles": strict,
              "cycle_histogram": hist, "best": None,
              "mirror_control": {"dice": len(mirrored), "pairs": comb(len(mirrored), 2),
                  "unequal_pairs": sum(matrix[i][j] != 0 for i,j in combinations(mirrored, 2))}}
    if best is not None:
        edges = []
        for i, j in zip(best, best[1:] + best[:1]):
            w, t, l = outcomes(dice[i], dice[j])
            edges.append({"wins": w, "ties": t, "losses": l, "margin": w-l})
        bottleneck = min(e["margin"] for e in edges)
        result["best"] = {"margin": bottleneck, "normalized": str(Fraction(bottleneck, sides**2)),
                          "dice": [list(dice[i]) for i in best], "edges": edges,
                          "optimal_cycles": hist[str(bottleneck)]}
    else:
        result["no_cycle_certificate"] = {"strict_threshold": 1,
                                          "triangles_at_or_above_threshold": strict,
                                          "examined_pairs": comb(n, 2)}
    if distinct:
        result["complement"] = dual_check(dice, matrix, hist, sides, cap, total)
    return result


def study():
    records = [solve(d, m, d * (m + 1) // 2, unique)
               for d, m, unique in product((4, 5, 6), (6, 8, 10), (False, True))]
    def passes(r):
        return r["best"] is not None and r["best"]["margin"] * 9 >= r["parameters"]["sides"]**2
    hits = [sum(passes(r) for r in records if r["parameters"]["distinct"] == distinct)
            for distinct in (False, True)]
    return {"study": "fixed-pip-central-budgets/1", "threshold": "1/9",
            "minimum_required_repeat_cases": 6, "cases_per_mode": 9,
            "passing_repeat_cases": hits[0], "passing_distinct_cases": hits[1],
            "hypothesis_supported_on_grid": hits[0] >= 6, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    single = sub.add_parser("solve", help="return one exact census as JSON")
    for key in ("sides", "cap", "sum"):
        single.add_argument(key, type=int)
    single.add_argument("--distinct", action="store_true", help="no duplicates within a die")
    sub.add_parser("study", help="return the registered comparison grid as JSON")
    check = sub.add_parser("verify", help="recompute and check a saved solve report")
    check.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result = solve(args.sides, args.cap, args.sum, args.distinct)
        elif args.command == "study":
            result = study()
        else:
            saved = json.loads(args.report.read_text(encoding="utf-8"))
            if not isinstance(saved, dict) or saved.get("schema") != SCHEMA:
                raise ValueError("expected a single solve report")
            params = saved.get("parameters")
            if not isinstance(params, dict) or set(params) != {"sides", "cap", "total", "distinct"}:
                raise ValueError("invalid report parameters")
            if json.dumps(solve(**params), sort_keys=True) != json.dumps(saved, sort_keys=True):
                raise ValueError("report differs from exact recomputation")
            result = {"verified": True, "parameters": params}
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
