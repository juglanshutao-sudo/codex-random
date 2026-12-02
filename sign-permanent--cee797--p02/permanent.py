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
