"""Exact, length-limited canonical coding for byte alphabets."""
from dataclasses import dataclass
from heapq import merge
from operator import attrgetter


@dataclass(slots=True, frozen=True)
class Item:
    weight: int
    symbol: int | None = None
    children: tuple = ()


def check_cap(cap):
    if type(cap) is not int or not 1 <= cap <= 255:
        raise ValueError("maximum length must be an integer from 1 to 255")


def check_symbol(symbol):
    if type(symbol) is not int or not 0 <= symbol <= 255:
        raise ValueError("symbol must be an integer from 0 to 255")


def optimal_lengths(counts, cap):
    """Binary package-merge. O(n log n + nL) time and O(nL) space."""
    check_cap(cap)
    leaves = []
    for symbol, count in counts.items():
        check_symbol(symbol)
        if type(count) is not int or count < 0:
            raise ValueError("frequency must be a nonnegative integer")
        if count:
            leaves.append(Item(count, symbol))
    leaves.sort(key=attrgetter("weight", "symbol"))
    n = len(leaves)
    if n > 1 << cap:
        raise ValueError(f"{n} symbols cannot fit within {cap} bits")
    if n < 2:
        return {item.symbol: 1 for item in leaves}

    # Each level offers a fresh copy of every leaf. Two adjacent lower-level
    # items have the same denomination as one item at the next level.
    level = leaves
    for _ in range(1, min(cap, n - 1)):
        pairs = [Item(a.weight + b.weight, children=(a, b))
                 for a, b in zip(level[::2], level[1::2])]
        level = list(merge(leaves, pairs, key=attrgetter("weight")))

    pending = level[:2 * n - 2]
    lengths = dict.fromkeys((item.symbol for item in leaves), 0)
    while pending:
        item = pending.pop()
        if item.symbol is None:
            pending.extend(item.children)
        else:
            lengths[item.symbol] += 1
    return lengths
