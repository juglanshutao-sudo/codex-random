"""Offline one-dimensional packing on positive integers. Python standard library."""
import argparse
import json
from pathlib import Path


def validate(capacity, items):
    if type(capacity) is not int or capacity < 1:
        raise ValueError("capacity must be a positive integer")
    if not isinstance(items, (list, tuple)) or len(items) > 100:
        raise ValueError("items must be an array with at most 100 entries")
    if any(type(v) is not int or not 1 <= v <= capacity for v in items):
        raise ValueError("each item must be an integer in 1..capacity")


def check_witness(capacity, items, bins):
    validate(capacity, items)
    if not isinstance(bins, list) or any(not isinstance(b, list) or not b for b in bins):
        raise ValueError("each used bin must be a nonempty array")
    ids = [i for b in bins for i in b]
    if any(type(i) is not int for i in ids) or sorted(ids) != list(range(len(items))):
        raise ValueError("witness must assign every original item index exactly once")
    if any(sum(items[i] for i in b) > capacity for b in bins):
        raise ValueError("overloaded bin")


def greedy(capacity, items, order, best_fit):
    bins, free = [], []
    probes = 0
    for i in order:
        size = items[i]
        chosen = None
        for j, space in enumerate(free):
            probes += 1
            if space >= size and (chosen is None or space < free[chosen]):
                chosen = j
                if not best_fit or space == size:
                    break
        if chosen is None:
            chosen = len(bins)
            bins.append([])
            free.append(capacity)
        bins[chosen].append(i)
        free[chosen] -= size
    return {"bins": bins, "probes": probes}


class BudgetReached(Exception):
    pass


def solve(capacity, items, budget=100000, pruning="residual"):
    validate(capacity, items)
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    if pruning not in ("classic", "residual"):
        raise ValueError("unknown pruning mode")
    order = sorted(range(len(items)), key=lambda i: -items[i])
    ffd = greedy(capacity, items, order, False)
    bfd = greedy(capacity, items, order, True)
    witness = min((ffd["bins"], bfd["bins"]), key=len)
    volume = (sum(items) + capacity - 1) // capacity
    large_count = sum(2 * v > capacity for v in items)
    lower = max(volume, large_count)
    nodes = 0
    failed_targets = []
    interrupted = False

    # suffix_bits[d] represents subset sums reachable using only items d..n-1.
    # Restrict pseudopolynomial workspace for very large integer capacities.
    enabled = pruning == "residual" and capacity <= 4096
    pruned = 0
    suffix_bits = []
    if enabled and lower < len(witness) and budget:
        suffix_bits = [1] * (len(items) + 1)
        mask = (1 << (capacity + 1)) - 1
        for d in reversed(range(len(order))):
            after = suffix_bits[d + 1]
            suffix_bits[d] = (after | (after << items[order[d]])) & mask

    def find(target):
        slack = target * capacity - sum(items)
        bins = [[] for _ in range(target)]
        free = [capacity] * target
        dead = set()

        def visit(depth):
            nonlocal nodes, pruned
            if nodes >= budget:
                raise BudgetReached
            nodes += 1
            if depth == len(order):
                return True
            key = depth, tuple(sorted(free))
            if key in dead:
                return False
            if suffix_bits:
                reachable = suffix_bits[depth]
                lost = 0
                for residual in free:
                    fits = reachable & ((1 << (residual + 1)) - 1)
                    lost += residual - (fits.bit_length() - 1)
                    if lost > slack:
                        dead.add(key)
                        pruned += 1
                        return False
            i = order[depth]
            tried = set()
            for j in sorted(range(target), key=free.__getitem__):
                space = free[j]
                if space < items[i] or space in tried:
                    continue
                tried.add(space)
                free[j] -= items[i]
                bins[j].append(i)
                if visit(depth + 1):
                    return True
                bins[j].pop()
                free[j] += items[i]
            dead.add(key)
            return False

        return [b for b in bins if b] if visit(0) else None

    while lower < len(witness):
        try:
            better = find(lower)
        except BudgetReached:
            interrupted = True
            break
        if better is not None:
            witness = better
            break
        failed_targets.append(lower)
        lower += 1
    for packing in (ffd["bins"], bfd["bins"], witness):
        check_witness(capacity, items, packing)
    result = {"capacity": capacity, "items": list(items), "ffd": ffd, "bfd": bfd,
            "volume_bound": volume, "large_bound": large_count, "lower": lower,
            "upper": len(witness), "witness": witness, "nodes": nodes,
            "failed_targets": failed_targets, "budget_exhausted": interrupted}
    if pruning == "residual":
        result.update(subset_enabled=enabled, subset_pruned=pruned)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON object with capacity and items")
    parser.add_argument("--budget", type=int, default=100000, help="DFS node limit")
    parser.add_argument("--pruning", choices=("classic", "residual"), default="residual",
                        help="use the original DFS or add suffix subset-sum pruning")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf8"))
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        result = solve(data["capacity"], data["items"], args.budget, args.pruning)
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
