"""Terminal-node binary codes. An input table's row order defines its alphabet."""

from heapq import heapify, heappop, heappush
from itertools import accumulate

METHODS = ("optimal", "huffman", "greedy")


def validate_weights(weights):
    if not 1 <= len(weights) <= 256:
        raise ValueError("provide 1 to 256 weights")
    if any(type(w) is not int or w <= 0 for w in weights):
        raise ValueError("weights must be positive integers")


def interval_solution(weights, *, bounded=True):
    """Weighted external path length, exact interval recurrence on [i, j)."""
    n = len(weights)
    prefix = list(accumulate(weights, initial=0))
    cost = [[0] * (n + 1) for _ in weights]
    cuts = [[0] * (n + 1) for _ in weights]
    visits = 0
    for width in range(2, n + 1):
        for i in range(n - width + 1):
            j = i + width
            # Additive nonnegative interval weights satisfy the quadrangle
            # inequality with equality. Leftmost optimal cuts are monotone:
            # cut[i,j-1] <= cut[i,j] <= cut[i+1,j].
            lower, upper = i + 1, j - 1
            if bounded and width > 2:
                lower, upper = cuts[i][j - 1], cuts[i + 1][j]
            visits += upper - lower + 1
            best = lower
            subcost = cost[i][best] + cost[best][j]
            for k in range(lower + 1, upper + 1):
                candidate = cost[i][k] + cost[k][j]
                if candidate < subcost:
                    best, subcost = k, candidate
            cuts[i][j] = best
            cost[i][j] = prefix[j] - prefix[i] + subcost

    def build(i, j):
        if j == i + 1:
            return i
        k = cuts[i][j]
        return build(i, k), build(k, j)

    return build(0, n), visits


def interval_tree(weights):
    tree, _ = interval_solution(weights)
    return tree


def greedy_tree(weights):
    prefix = list(accumulate(weights, initial=0))

    def build(i, j):
        if j == i + 1:
            return i
        k = min(range(i + 1, j), key=lambda k: abs(2 * prefix[k] - prefix[i] - prefix[j]))
        return build(i, k), build(k, j)

    return build(0, len(weights))


def huffman_tree(weights):
    heap = [(w, i, i) for i, w in enumerate(weights)]
    heapify(heap)
    serial = len(heap)
    while len(heap) > 1:
        wa, _, a = heappop(heap)
        wb, _, b = heappop(heap)
        heappush(heap, (wa + wb, serial, (a, b)))
        serial += 1
    return heap[0][2]


def codes_for(weights, method):
    validate_weights(weights)
    builders = {"optimal": interval_tree, "huffman": huffman_tree, "greedy": greedy_tree}
    if method not in builders:
        raise ValueError("unknown tree method")
    root = builders[method](weights)
    codes = [""] * len(weights)
    stack = [(root, "")]
    while stack:
        tree, bits = stack.pop()
        if isinstance(tree, int):
            codes[tree] = bits
        else:
            left, right = tree
            stack.extend(((left, bits + "0"), (right, bits + "1")))
    return codes


def weighted_cost(weights, codes):
    return sum(w * len(code) for w, code in zip(weights, codes, strict=True))
