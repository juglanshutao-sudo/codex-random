"""Finite secretary rules with ordinal ties. Ranks increase with quality."""
import argparse
from fractions import Fraction
from functools import lru_cache
from math import prod

POLICIES = ("strict", "weak", "random")
ZERO, ONE = Fraction(0), Fraction(1)


def validate(counts, weights, skip):
    if not counts or len(counts) != len(weights):
        raise ValueError("counts and weights must have the same positive length")
    if any(type(i) is not int or i <= 0 for i in (*counts, *weights)):
        raise ValueError("counts and weights must be positive integers")
    if type(skip) is not int or not 0 <= skip < sum(counts):
        raise ValueError("skip must be in [0, N)")
    if sum(counts) > 100 or prod(c + 1 for c in counts) > 60000:
        raise ValueError("exact solver limit: at most 100 items and 60000 histogram states")


def exact(counts, weights, skip, policy):
    """Exact probability of taking any top rank. Empty selection loses."""
    counts, weights = tuple(counts), tuple(weights)
    validate(counts, weights, skip)
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    n = sum(counts)
    top = len(counts) - 1

    @lru_cache(None)
    def visit(left):
        remaining = sum(left)
        if remaining == 0:
            return ZERO
        seen = [count - rest for count, rest in zip(counts, left)]
        record = max((j for j, count in enumerate(seen) if count), default=-1)
        mass = sum(rest * w for rest, w in zip(left, weights))
        success = ZERO
        for rank, rest in enumerate(left):
            if not rest:
                continue
            stop = ZERO
            if n - remaining >= skip:
                if rank > record or (rank == record and policy == "weak"):
                    stop = ONE
                elif rank == record and policy == "random":
                    # Relative insertion positions within a rank are independent uniforms.
                    stop = Fraction(1, seen[rank] + 1)
            branch = stop if rank == top else ZERO
            if stop != ONE:
                after = left[:rank] + (rest - 1,) + left[rank + 1:]
                branch += (1 - stop) * visit(after)
            success += Fraction(rest * weights[rank], mass) * branch
        return success

    result = visit(counts)
    visit.cache_clear()
    return result


def select(stream, skip, policy):
    """Read (rank, unique priority) pairs only through the irrevocable decision.

    Return selected arrival index (zero-based), or None after exhausting input.
    """
    if policy not in POLICIES or type(skip) is not int or skip < 0:
        raise ValueError("invalid policy or skip")
    best = None
    for index, (rank, priority) in enumerate(stream):
        key = (rank, priority) if policy == "random" else (rank,)
        eligible = best is None or key > best or (policy == "weak" and key == best)
        if index >= skip and eligible:
            return index
        if best is None or key > best:
            best = key
    return None


def csv_ints(value):
    try:
        return tuple(int(x) for x in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected comma-separated integers") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=csv_ints, required=True, help="counts, worst rank to best")
    parser.add_argument("--weights", type=csv_ints, help="positive arrival weight per person at each rank")
    parser.add_argument("--skip", type=int, required=True, help="number observed before accepting records")
    args = parser.parse_args()
    weights = args.weights or (1,) * len(args.counts)
    try:
        for policy in POLICIES:
            chance = exact(args.counts, weights, args.skip, policy)
            print(f"{policy:7} {float(chance):.6f}  {chance}")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
