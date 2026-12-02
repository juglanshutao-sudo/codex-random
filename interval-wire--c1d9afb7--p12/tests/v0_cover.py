"""Feasibility experiment: two independent lifetimes for the same undirected edge."""
from itertools import combinations_with_replacement

def nodes_for(left, right, size):
    left += size
    right += size
    nodes = set()
    while left < right:
        if left % 2:
            nodes.add(left)
            left += 1
        if right % 2:
            right -= 1
            nodes.add(right)
        left //= 2
        right //= 2
    return nodes

def experiment():
    histories = leaves = 0
    for length in range(1, 12):
        size = 1 << (length - 1).bit_length()
        spans = [(a, b) for a in range(length) for b in range(a + 1, length + 1)]
        for first, second in combinations_with_replacement(spans, 2):
            covers = [nodes_for(*span, size) for span in (first, second)]
            histories += 1
            for tick in range(length):
                ancestor = tick + size
                counts = [0, 0]
                while ancestor:
                    for i, cover in enumerate(covers):
                        counts[i] += ancestor in cover
                    ancestor //= 2
                expected = [int(a <= tick < b) for a, b in (first, second)]
                assert counts == expected, (length, tick, first, second, counts)
                leaves += 1
    print(f"PASS interval pairs={histories} leaf checks={leaves} maximum timeline=11")

if __name__ == '__main__':
    experiment()
