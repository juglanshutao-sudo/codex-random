"""Reproducible order generators. Unknown orders fail explicitly."""
import random

ORDERS = ("hot-first", "hot-last", "round-robin", "block-shuffle", "unit-shuffle")


def validate_bag(bag):
    if not isinstance(bag, dict) or any(
        not isinstance(key, str) or not key or type(n) is not int or n < 1
        for key, n in bag.items()
    ):
        raise ValueError("A bag must be a JSON object from nonempty string to positive integer count")
    return bag


def arrange(bag, order, seed):
    keys = sorted(bag, key=lambda key: (-bag[key], key))
    if order == "round-robin":
        active = [(key, bag[key]) for key in keys]
        while active:
            yield from (key for key, _ in active)
            active = [(key, n - 1) for key, n in active if n > 1]
        return
    if order == "hot-last":
        keys.reverse()
    elif order == "block-shuffle":
        random.Random(seed).shuffle(keys)
    elif order not in ("hot-first", "unit-shuffle"):
        raise ValueError(f"unknown order: {order}")
    if order == "unit-shuffle":
        items = [key for key in keys for _ in range(bag[key])]
        random.Random(seed).shuffle(items)
        yield from items
    else:
        for key in keys:
            for _ in range(bag[key]):
                yield key


def permutations(bag):
    """Yield unique multiset permutations, without building an n! intermediate."""
    remaining = dict(sorted(bag.items()))
    length = sum(bag.values())
    prefix = []

    def visit():
        if len(prefix) == length:
            yield tuple(prefix)
            return
        for key in remaining:
            if remaining[key]:
                remaining[key] -= 1
                prefix.append(key)
                yield from visit()
                prefix.pop()
                remaining[key] += 1

    yield from visit()
