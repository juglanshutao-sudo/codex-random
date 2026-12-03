"""Four-state transfer matrices for binary, radius-one cellular automata."""
from functools import lru_cache

IDENTITY = tuple(tuple(int(i == j) for j in range(4)) for i in range(4))


@lru_cache(maxsize=256)
def transitions(rule):
    if type(rule) is not int or not 0 <= rule <= 255:
        raise ValueError("rule must be an integer from 0 to 255")
    matrices = [[[0] * 4 for _ in range(4)] for _ in range(2)]
    for pair in range(4):
        for right in (0, 1):
            triple = 2 * pair + right
            bit = (rule >> triple) & 1
            matrices[bit][pair][triple % 4] = 1
    return tuple(tuple(tuple(row) for row in m) for m in matrices)


def product(a, b):
    # Four rows, indexed by the initial and terminal adjacent pair.
    cols = tuple(zip(*b))
    return tuple(tuple(x*v + y*w + z*r + t*s for v, w, r, s in cols)
                 for x, y, z, t in a)


def validate_word(word):
    if not isinstance(word, str) or not word or set(word) - {"0", "1"}:
        raise ValueError("target must be a nonempty binary word")


def word_product(rule, word):
    validate_word(word)
    transfers = transitions(rule)
    result = IDENTITY
    for bit in word:
        result = product(result, transfers[int(bit)])
    return result


def boundary_counts(matrix):
    return sum(matrix[i][i] for i in range(4)), sum(map(sum, matrix))


def repeated_product(rule, pattern, repetitions=1):
    if type(repetitions) is not int or repetitions < 1:
        raise ValueError("repeat must be a positive integer")
    factor = word_product(rule, pattern)
    if repetitions == 1:
        return factor
    result = IDENTITY
    while repetitions:
        if repetitions & 1:
            result = product(result, factor)
        repetitions >>= 1
        if repetitions:
            factor = product(factor, factor)
    return result


def witness(rule, target, closed_matrix=None):
    """Return a labelled predecessor in target coordinates, or None if absent."""
    validate_word(target)
    if closed_matrix is None:
        closed_matrix = word_product(rule, target)
    start = next((i for i in range(4) if closed_matrix[i][i]), None)
    if start is None:
        return None
    edges = transitions(rule)
    # suffix[i] marks all pair states from which target[i:] can return to start.
    suffix = bytearray(len(target) + 1)
    suffix[-1] = 1 << start
    for i in reversed(range(len(target))):
        rows = edges[int(target[i])]
        available = suffix[i+1]
        for state, row in enumerate(rows):
            if any(arc and available & (1 << dest) for dest, arc in enumerate(row)):
                suffix[i] |= 1 << state
    state = start
    bits = []
    for i, bit in enumerate(target):
        bits.append(str(state & 1))
        state = next(dest for dest, edge in enumerate(edges[int(bit)][state])
                     if edge and suffix[i+1] & (1 << dest))
    if state != start:
        raise ArithmeticError("witness path failed to close")
    return "".join(bits)


def census_rows(rule, length):
    """Stream each labelled target and its two counts, sharing common prefixes."""
    if type(length) is not int or length < 1:
        raise ValueError("length must be a positive integer")
    edges = transitions(rule)
    pending = [("", IDENTITY)]
    while pending:
        prefix, matrix = pending.pop()
        if len(prefix) == length:
            yield (prefix, *boundary_counts(matrix))
        else:
            for bit in (1, 0):
                pending.append((prefix + str(bit), product(matrix, edges[bit])))


def indexed_witness(rule, target, matrix, index):
    """Select a closed walk in start-pair and then next-pair order, indexed from zero."""
    if not 0 <= index < sum(matrix[i][i] for i in range(4)):
        raise ValueError("index must be less than the closed count and nonnegative")
    for start in range(4):
        if index < matrix[start][start]:
            break
        index -= matrix[start][start]
    edges = transitions(rule)
    ways = [None] * (len(target) + 1)
    ways[-1] = tuple(int(state == start) for state in range(4))
    for t in range(len(target) - 1, -1, -1):
        ways[t] = tuple(sum(ways[t + 1][dest] for dest, arc in enumerate(row) if arc)
                        for row in edges[int(target[t])])
    state = start
    bits = []
    for t, bit in enumerate(target):
        bits.append(str(state & 1))
        for dest, arc in enumerate(edges[int(bit)][state]):
            if arc:
                count = ways[t + 1][dest]
                if index < count:
                    state = dest
                    break
                index -= count
    return "".join(bits)
