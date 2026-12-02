"""Independent exhaustive oracle: reduce the complete ordered tree bottom-up."""
from collections import Counter
from itertools import permutations, product


def oracle_widths(variables, table, order):
    """Build an ordered leaf array, fold adjacent children, count distinct pairs."""
    positions = [variables.index(var) for var in order]
    layer = [table[sum(bit << pos for bit, pos in zip(bits, positions))]
             for bits in product((0, 1), repeat=len(order))]
    next_id = 2
    widths = []
    for _ in reversed(order):
        identifiers = {}
        parents = []
        for low, high in zip(layer[::2], layer[1::2]):
            if low == high:
                parents.append(low)
                continue
            if (low, high) not in identifiers:
                identifiers[low, high] = next_id
                next_id += 1
            parents.append(identifiers[low, high])
        layer = parents
        widths.append(len(identifiers))
    return tuple(reversed(widths))


def oracle_spectrum(variables, table):
    counts = Counter()
    for order in permutations(variables):
        widths = oracle_widths(variables, table, order)
        counts[sum(widths), max(widths, default=0)] += 1
    return counts


if __name__ == "__main__":
    names = ("a", "b", "x", "y")
    values = [int((i & 3) == (i >> 2)) for i in range(16)]
    for order in (("a", "b", "x", "y"), ("a", "x", "b", "y")):
        print(",".join(order), oracle_widths(names, values, order))
    print("joint spectrum", sorted(oracle_spectrum(names, values).items()))
