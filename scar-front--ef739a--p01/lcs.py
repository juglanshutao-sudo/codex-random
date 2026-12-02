"""Exact LCS lengths for two sequences of hashable tokens."""
from bisect import bisect_left
from collections import Counter, defaultdict


def dense(left, right):
    """Evaluate every cell of the usual prefix-length matrix using two rows."""
    previous = [0] * (len(right) + 1)
    for token in left:
        row = [0]
        for j, other in enumerate(right, 1):
            if token == other:
                value = previous[j - 1] + 1
            else:
                value = max(row[-1], previous[j])
            row.append(value)
        previous = row
    return previous[-1]


def sparse(left, right):
    """Each tail is the earliest right endpoint for its subsequence length."""
    occurrences = defaultdict(list)
    for pos, token in enumerate(right):
        occurrences[token].append(pos)
    tails = []
    for token in left:
        for pos in reversed(occurrences.get(token, ())):
            length = bisect_left(tails, pos)
            if length == len(tails):
                tails.append(pos)
            else:
                tails[length] = pos
    return len(tails)


def bitvector(left, right):
    """Bits set in the frontier mark unit rises along a DP row."""
    masks = {}
    for pos, token in enumerate(right):
        masks[token] = masks.get(token, 0) | (1 << pos)
    frontier = 0
    for token in left:
        candidates = masks.get(token, 0) | frontier
        starts = (frontier << 1) | 1
        frontier = candidates & ~(candidates - starts)
    return frontier.bit_count()


def match_count(left, right):
    counts = Counter(right)
    return sum(counts[token] for token in left)


METHODS = {"sparse": sparse, "bit": bitvector}
