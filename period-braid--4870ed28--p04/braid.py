"""Crossover sequence construction and contrast-specific least-squares weights."""
import math


def schedule(k, design):
    """Return a minimal sequence block. Labels and periods are zero-based."""
    if k < 2 or design not in ("cyclic", "williams"):
        raise ValueError("select at least two treatments and cyclic or williams")
    base = list(range(k))
    if design == "williams":
        base = [0] + [(p+1)//2 if p % 2 else k-p//2 for p in range(1, k)]
    rows = [tuple((t + shift) % k for t in base) for shift in range(k)]
    if design == "williams" and k % 2:
        rows += [row[::-1] for row in rows]
    return rows


def audit(rows):
    k = len(rows[0])
    positions = [[0]*k for _ in range(k)]
    pairs = [[0]*k for _ in range(k)]
    for row in rows:
        for period, treatment in enumerate(row):
            positions[period][treatment] += 1
            if period:
                pairs[row[period-1]][treatment] += 1
    distinct = {pairs[i][j] for i in range(k) for j in range(k) if i != j}
    return {"sequences": rows, "period_by_treatment": positions, "predecessor_by_current": pairs,
            "period_balanced": all(len(set(counts)) == 1 for counts in positions),
            "predecessor_balanced": len(distinct) == 1 and all(pairs[i][i] == 0 for i in range(k))}


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def contrast_weights(cells, k, adjusted, first=0, last=None):
    """FWL weights for last minus first. Each cell is (subject, period, current, previous).

    Remove subject means, then project out independent period, other current
    and (when requested) preceding-treatment contrasts. Nuisance rank loss is
    harmless. A target in that span makes this particular contrast unidentified.
    """
    if last is None:
        last = k-1
    if not (0 <= first < k and 0 <= last < k and first != last):
        raise ValueError("contrast requires two distinct treatment labels")
    groups = {}
    for i, cell in enumerate(cells):
        groups.setdefault(cell[0], []).append(i)
    basis = []

    def residual(column, level):
        v = [float(c[column] == level) for c in cells]
        for indexes in groups.values():
            mean = math.fsum(v[i] for i in indexes)/len(indexes)
            for i in indexes:
                v[i] -= mean
        # Reorthogonalize to avoid treating rounding noise as another direction.
        for _ in range(2):
            for unit in basis:
                loading = dot(unit, v)
                v = [a - loading*b for a, b in zip(v, unit)]
        return v

    columns = [(1, p) for p in range(1, k)]
    columns += [(2, t) for t in range(k) if t not in (first, last)]
    if adjusted:
        # The common carryover after period one is absorbed by period effects.
        columns += [(3, t) for t in range(1, k)]
    threshold = 1e-20 * max(1, len(cells))
    for column, level in columns:
        v = residual(column, level)
        norm2 = dot(v, v)
        if norm2 > threshold:
            length = math.sqrt(norm2)
            basis.append([x/length for x in v])
    target = residual(2, last)
    norm2 = dot(target, target)
    if norm2 <= threshold:
        return None
    return [x/norm2 for x in target]
