"""Optimal stopping on uniform finite grade orders, observing only <, =, > versus the past maximum."""
import argparse
import json
from math import factorial, prod
from fractions import Fraction


class Node:
    def __init__(self):
        self.top = 0
        self.visits = 0
        self.children = {}


def frontier(counts, skip):
    counts = tuple(counts)
    if not counts or any(type(c) is not int or c < 1 for c in counts):
        raise ValueError("positive counts required")
    n = sum(counts)
    if type(skip) is not int or not 0 <= skip < n or n > 20:
        raise ValueError("need 0 <= skip < N <= 20")
    ways = factorial(n) // prod(factorial(c) for c in counts)
    if ways > 1_000_000:
        raise ValueError("more than one million equiprobable orders")
    root = Node()
    left = list(counts)
    def expand(parent, best, remaining, prefix_ways):
        for rank, amount in enumerate(left):
            if not amount:
                continue
            observation = (rank > best) - (rank < best)
            if observation not in parent.children:
                parent.children[observation] = Node()
            node = parent.children[observation]
            completions = prefix_ways * amount // remaining
            node.visits += completions
            if rank == len(counts)-1:
                node.top += completions
            if remaining > 1:
                left[rank] -= 1
                expand(node, max(rank, best), remaining-1, completions)
                left[rank] += 1
    expand(root, -1, n, ways)
    def evaluate(node, depth):
        below = sum(evaluate(child, depth+1) for child in node.children.values())
        return max(node.top, below) if depth > skip else below
    wins = evaluate(root, 0)
    return dict(counts=counts, skip=skip, equiprobable_orders=ways, optimal_wins=wins,
                success_fraction=str(Fraction(wins, ways)), success_rate=wins/ways)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--counts", default="3,3,3,3")
    ap.add_argument("--skip", type=int, default=4)
    args = ap.parse_args()
    try:
        print(json.dumps(frontier(list(map(int, args.counts.split(","))), args.skip), indent=2))
    except ValueError as exc:
        ap.error(str(exc))
