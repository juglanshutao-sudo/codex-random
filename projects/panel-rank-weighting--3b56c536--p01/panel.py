#!/usr/bin/env python3
"""Exact panel-weighted Kemeny analysis on complete strict rankings."""
import argparse
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import json
from math import lcm
from pathlib import Path
import random
import sys

MAX_NAMES = 14


def names(value, field):
    if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
        raise ValueError(f"{field} must be an array of nonempty string names")
    if len(set(value)) != len(value):
        raise ValueError(f"{field} must contain each name exactly once")
    return value


def validate(profile):
    if not isinstance(profile, dict):
        raise ValueError("expected a JSON object")
    candidates = names(profile.get("candidates"), "candidates")
    if not 2 <= len(candidates) <= MAX_NAMES:
        raise ValueError(f"expected 2 to {MAX_NAMES} candidates")
    ballots = profile.get("ballots")
    if not isinstance(ballots, list) or not ballots:
        raise ValueError("expected at least one ballot")
    for i, ballot in enumerate(ballots):
        if not isinstance(ballot, dict) or not isinstance(ballot.get("group"), str) or not ballot["group"].strip():
            raise ValueError(f"ballot {i} needs a nonempty string group")
        if set(names(ballot.get("order"), f"ballot {i} order")) != set(candidates):
            raise ValueError(f"ballot {i} must rank all declared candidates")
    if "truth" in profile and set(names(profile["truth"], "truth")) != set(candidates):
        raise ValueError("truth must rank all declared candidates")


def distance(order, reference):
    position = {x: i for i, x in enumerate(reference)}
    return sum(position[x] > position[y] for i, x in enumerate(order) for y in order[i + 1:])


def solve(profile, mode):
    """Build integer contradiction costs and recover optimal first choices."""
    labels = sorted(profile["candidates"])
    n = len(labels)
    index = {x: i for i, x in enumerate(labels)}
    groups = Counter(b["group"] for b in profile["ballots"])
    scale = lcm(*groups.values()) if mode == "group" else 1
    costs = [[0] * n for _ in labels]
    for ballot in profile["ballots"]:
        weight = scale // groups[ballot["group"]] if mode == "group" else 1
        order = [index[x] for x in ballot["order"]]
        for i, earlier in enumerate(order):
            for later in order[i + 1:]:
                costs[later][earlier] += weight

    def indices(mask):
        while mask:
            bit = mask & -mask
            yield bit.bit_length() - 1
            mask ^= bit

    full = (1 << n) - 1
    choice = {}

    def head_cost(mask, head):
        tail = mask ^ (1 << head)
        return optimum(tail) + sum(costs[head][other] for other in indices(tail))

    @lru_cache(maxsize=None)
    def optimum(mask):
        if not mask:
            return 0
        value, first = min((head_cost(mask, head), head) for head in indices(mask))
        choice[mask] = first
        return value

    best = optimum(full)
    by_first = [head_cost(full, h) for h in range(n)]
    winners = [x for x, loss in zip(labels, by_first) if loss == best]
    witness = []
    mask = full
    while mask:
        head = choice[mask]
        witness.append(labels[head])
        mask ^= 1 << head
    result = {
        "objective": str(Fraction(best, scale)),
        "loss_by_first": {x: str(Fraction(v, scale)) for x, v in zip(labels, by_first)},
        "winners": winners,
        "witness": witness,
    }
    truth_rank = {label: index for index, label in enumerate(profile.get("truth", []))}
    @lru_cache(maxsize=None)
    def family(mask):
        """Number of optimal suffixes and extreme distances to the known order."""
        if not mask:
            return 1, 0, 0
        count, least, greatest = 0, None, 0
        for head in indices(mask):
            if head_cost(mask, head) != optimum(mask):
                continue
            tail = mask ^ (1 << head)
            ways, lower, upper = family(tail)
            inversions = (sum(truth_rank[labels[other]] < truth_rank[labels[head]]
                              for other in indices(tail)) if truth_rank else 0)
            count += ways
            least = inversions + lower if least is None else min(least, inversions + lower)
            greatest = max(greatest, inversions + upper)
        return count, least, greatest

    count, least, greatest = family(full)
    result["optimal_orders"] = count
    result["optimal_orders_by_first"] = {
        label: family(full ^ (1 << i))[0] if by_first[i] == best else 0
        for i, label in enumerate(labels)}
    if truth_rank:
        result["optimal_truth_distance_range"] = [least, greatest]
    family.cache_clear()
    if "truth" in profile:
        truth = profile["truth"]
        result["credit"] = str(Fraction(int(truth[0] in winners), len(winners)))
        result["witness_distance"] = distance(witness, truth)
    optimum.cache_clear()
    return result


def analyze(profile):
    validate(profile)
    return {mode: solve(profile, mode) for mode in ("ballot", "group")}


def perturb(order, steps, rng):
    result = order.copy()
    for _ in range(steps):
        i = rng.randrange(len(order) - 1)
        if rng.randrange(2):
            result[i], result[i + 1] = result[i + 1], result[i]
    return result


def simulate(seed, sizes, regime, n=5, prototype_steps=8, jitter_steps=1):
    if not 2 <= n <= MAX_NAMES or not sizes or min(sizes) < 1:
        raise ValueError(f"need 2–{MAX_NAMES} candidates and positive group sizes")
    if regime not in ("independent", "shared") or min(prototype_steps, jitter_steps) < 0:
        raise ValueError("unknown regime or negative swap proposal count")

    def stream(tag):
        return random.Random(f"panel-v1|{seed}|{tag}")

    candidates = [chr(65 + i) for i in range(n)]
    truth = candidates.copy()
    stream("truth").shuffle(truth)
    ballots = []
    for group, size in enumerate(sizes):
        for member in range(size):
            prototype_id = 0 if regime == "shared" else member
            prototype = perturb(truth, prototype_steps, stream(f"proto|{group}|{prototype_id}"))
            order = perturb(prototype, jitter_steps, stream(f"jitter|{group}|{member}"))
            ballots.append({"group": f"g{group + 1}", "order": order})
    return {"candidates": candidates, "ballots": ballots, "truth": truth}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("analyze", help="score a JSON profile using both rules")
    compare.add_argument("file", help="path to profile, or - for stdin")
    gen = sub.add_parser("simulate", help="emit a seeded JSON profile for analyze")
    gen.add_argument("--seed", type=int, required=True)
    gen.add_argument("--sizes", type=int, nargs="+", default=[13, 1, 1, 1])
    gen.add_argument("--regime", choices=["independent", "shared"], default="shared")
    gen.add_argument("--candidates", type=int, default=5)
    gen.add_argument("--prototype-steps", type=int, default=8)
    gen.add_argument("--jitter-steps", type=int, default=1)
    args = parser.parse_args()
    try:
        if args.command == "analyze":
            source = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            result = analyze(json.loads(source))
        else:
            result = simulate(args.seed, args.sizes, args.regime, args.candidates,
                              args.prototype_steps, args.jitter_steps)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"panel: {exc}\n")


if __name__ == "__main__":
    main()
