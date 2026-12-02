"""Open-boundary, four-neighbor square lattice site percolation."""
from collections import deque
from math import comb, fsum


def adjacency(side):
    neighbors = []
    for site in range(side * side):
        row, col = divmod(site, side)
        candidates = []
        if row:
            candidates.append(site - side)
        if row + 1 < side:
            candidates.append(site + side)
        if col:
            candidates.append(site - 1)
        if col + 1 < side:
            candidates.append(site + 1)
        neighbors.append(tuple(candidates))
    return neighbors


def threshold(order, side, neighbors):
    """Find first occupied count spanning top-to-bottom using weighted union/find."""
    count = side * side
    parent = [-1] * count
    size = [1] * count
    boundary = [0] * count

    def root(site):
        while site != parent[site]:
            parent[site] = parent[parent[site]]
            site = parent[site]
        return site

    for k, site in enumerate(order, 1):
        parent[site] = site
        component = site
        boundary[site] = (1 if site < side else 0) | (2 if site >= count - side else 0)
        for other in neighbors[site]:
            if parent[other] < 0:
                continue
            other_root = root(other)
            if component == other_root:
                continue
            if size[component] < size[other_root]:
                component, other_root = other_root, component
            parent[other_root] = component
            size[component] += size[other_root]
            boundary[component] |= boundary[other_root]
        if boundary[component] == 3:
            return k
    raise ValueError("complete permutation must cross")


def bfs_crossing(occupied, side):
    """Return crossing and count of popped sites. Geometry is independent of UF."""
    queue = deque(i for i in range(side) if occupied[i])
    seen = set(queue)
    popped = 0
    while queue:
        site = queue.popleft()
        popped += 1
        row, col = divmod(site, side)
        if row == side - 1:
            return True, popped
        for rr, cc in ((row-1, col), (row+1, col), (row, col-1), (row, col+1)):
            if 0 <= rr < side and 0 <= cc < side:
                nxt = rr * side + cc
                if occupied[nxt] and nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
    return False, popped


def binomial_survival(n, p):
    """Table indexed by t, including zero, for P(Bin(n,p) >= t)."""
    if not 0 <= p <= 1 or n < 0:
        raise ValueError("require n >= 0 and 0 <= p <= 1")
    if p == 0:
        return [1.0] + [0.0] * n
    if p == 1:
        return [1.0] * (n + 1)
    mode = min(n, int((n + 1) * p))
    weight = [0.0] * (n + 1)
    weight[mode] = 1.0
    for k in range(mode, 0, -1):
        weight[k-1] = weight[k] * k / (n-k+1) * ((1-p)/p)
    for k in range(mode, n):
        weight[k+1] = weight[k] * (n-k) / (k+1) * (p/(1-p))
    total = fsum(weight)
    cumulative = 0.0
    for k in range(n, -1, -1):
        cumulative += weight[k]
        weight[k] = min(1.0, cumulative / total)
    weight[0] = 1.0
    return weight


def exact_counts(side):
    if not 1 <= side <= 4:
        raise ValueError("exhaustive enumeration supports side 1 through 4")
    n = side * side
    counts = [0] * (n + 1)
    for mask in range(1 << n):
        occupied = [(mask >> i) & 1 for i in range(n)]
        if bfs_crossing(occupied, side)[0]:
            counts[mask.bit_count()] += 1
    return counts


def exact_curves(side, probabilities):
    """Enumerate finite probabilities and exact single-permutation covariance."""
    n = side * side
    counts = exact_counts(side)
    cdf = [count / comb(n, k) for k, count in enumerate(counts)]
    mass = [0.0] + [b-a for a, b in zip(cdf, cdf[1:])]
    tables = [binomial_survival(n, p) for p in probabilities]
    curve = [fsum(c * p**k * (1-p)**(n-k) for k, c in enumerate(counts))
             for p in probabilities]
    covariance = [[fsum(m * (a-x) * (b-y) for m, a, b in zip(mass, left, right))
                   for right, y in zip(tables, curve)] for left, x in zip(tables, curve)]
    return dict(side=side, probabilities=probabilities, counts=counts, crossing=curve,
                threshold_mass=mass, single_permutation_covariance=covariance)
