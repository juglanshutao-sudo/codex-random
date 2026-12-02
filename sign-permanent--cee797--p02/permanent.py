"""Exact integer operations and graph structure for the signing experiment."""


def determinant(matrix):
    """Fraction-free Gaussian elimination (Bareiss), including row swaps."""
    a = [list(row) for row in matrix]
    n = len(a)
    sign = previous = 1
    for k in range(n - 1):
        pivot_row = next((r for r in range(k, n) if a[r][k]), None)
        if pivot_row is None:
            return 0
        if pivot_row != k:
            a[k], a[pivot_row] = a[pivot_row], a[k]
            sign = -sign
        pivot = a[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                a[i][j] = (pivot * a[i][j] - a[i][k] * a[k][j]) // previous
            a[i][k] = 0
        previous = pivot
    return sign * a[-1][-1] if n else 1


def matchings(matrix):
    """Row-by-row DP. Each key is the set of columns already occupied."""
    ways = {0: 1}
    for row in matrix:
        following = {}
        columns = sum(1 << j for j, edge in enumerate(row) if edge)
        for mask, count in ways.items():
            free = columns & ~mask
            while free:
                bit = free & -free
                key = mask | bit
                following[key] = following.get(key, 0) + count
                free ^= bit
        ways = following
    return ways.get((1 << len(matrix)) - 1, 0)


def score_law(matrix, max_rank):
    """Gauge-fix forest signs to +1; enumerate the remaining independent chords."""
    from collections import Counter
    from itertools import product

    n = len(matrix)
    parents = list(range(2 * n))

    def root(vertex):
        while vertex != parents[vertex]:
            parents[vertex] = parents[parents[vertex]]
            vertex = parents[vertex]
        return vertex

    chords = []
    for i, row in enumerate(matrix):
        for j, edge in enumerate(row):
            if not edge:
                continue
            u, v = root(i), root(n + j)
            if u == v:
                chords.append((i, j))
            else:
                parents[u] = v
    rank = len(chords)
    if rank > max_rank:
        return rank, None
    signed = [list(row) for row in matrix]
    counts = Counter()
    for signs in product((-1, 1), repeat=rank):
        for (i, j), value in zip(chords, signs):
            signed[i][j] = value
        counts[determinant(signed) ** 2] += 1
    return rank, counts


def cycles(sizes):
    n = sum(sizes)
    matrix = [[0] * n for _ in range(n)]
    offset = 0
    for size in sizes:
        for i in range(size):
            matrix[offset + i][offset + i] = 1
            matrix[offset + i][offset + (i + 1) % size] = 1
        offset += size
    return matrix


def suite(n):
    """Balanced partitions for each feasible component count, then controls."""
    for c in range(1, n // 2 + 1):
        quotient, remainder = divmod(n, c)
        sizes = [quotient + 1] * remainder + [quotient] * (c - remainder)
        yield 'cycle-' + '-'.join(map(str, sizes)), cycles(sizes), c
    one_chord = cycles([n])
    one_chord[0][2] = 1
    yield 'cycle-plus-chord', one_chord, None
    bridge = cycles([2, n - 2])
    bridge[0][2] = 1
    yield 'cycles-plus-bridge', bridge, None
    triangular = [[int(i <= j <= i + 1) for j in range(n)] for i in range(n)]
    yield 'triangular', triangular, None
    blocked = [[int(j == 0 if i < 2 else j == i) for j in range(n)] for i in range(n)]
    yield 'hall-obstruction', blocked, None
