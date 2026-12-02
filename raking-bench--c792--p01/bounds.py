"""Sharp single-cell identification intervals from exact transportation cuts."""
from decimal import Decimal
from fractions import Fraction
from math import lcm


def exact_vector(values):
    if not isinstance(values, (tuple, list)) or not 1 <= len(values) <= 12:
        raise ValueError("each dimension must have 1 to 12 entries")
    result = []
    for value in values:
        if type(value) not in (int, float, Decimal):
            raise ValueError("bounds require nonnegative JSON numbers")
        number = Fraction(str(value))
        if number < 0:
            raise ValueError("bounds require nonnegative JSON numbers")
        result.append(number)
    return result


def cell_bounds(seed, rows, columns):
    """Minimum and maximum of each cell over all feasible nonnegative tables."""
    rows = exact_vector(rows)
    columns = exact_vector(columns)
    if not isinstance(seed, (list, tuple)) or len(seed) != len(rows):
        raise ValueError("seed needs one row per row target")
    allowed = [exact_vector(row) for row in seed]
    if any(len(row) != len(columns) for row in allowed):
        raise ValueError("seed needs one column per column target")
    if sum(rows) != sum(columns) or not sum(rows):
        raise ValueError("bounds require exactly equal positive row and column totals")
    unit = lcm(*(x.denominator for x in rows+columns))
    demand = [int(x*unit) for x in rows]
    capacity = [int(x*unit) for x in columns]
    row_edges = [sum(1 << j for j, x in enumerate(row) if x) for row in allowed]
    col_edges = [sum(1 << i for i, x in enumerate(col) if x) for col in zip(*allowed)]

    def show(amount):
        return str(Fraction(amount, unit))

    cuts = []
    for mask in range(1, 1 << len(rows)):
        subset = [i for i in range(len(rows)) if mask & (1 << i)]
        neighbors = 0
        for i in subset:
            neighbors |= row_edges[i]
        reachable = [j for j in range(len(columns)) if neighbors & (1 << j)]
        needed = sum(demand[i] for i in subset)
        available = sum(capacity[j] for j in reachable)
        if needed > available:
            return {"status": "infeasible", "cut": {"rows": subset, "reachable_columns": reachable,
                    "demand": show(needed), "capacity": show(available), "deficit": show(needed-available)}}
        cuts.append((mask, available-needed))

    minimum, maximum = [], []
    for i, row in enumerate(allowed):
        low_row, high_row = [], []
        for j, permitted in enumerate(row):
            lo = hi = 0
            if permitted:
                hi = min(demand[i], capacity[j])
                for mask, slack in cuts:
                    suppliers = mask & col_edges[j]
                    if suppliers == 1 << i:
                        # Removing (i,j) takes all of j's capacity from this cut.
                        lo = max(lo, capacity[j]-slack)
                    elif suppliers and not mask & (1 << i):
                        # j remains accessible; its capacity shrinks by the fixed mass.
                        hi = min(hi, slack)
            low_row.append(show(lo))
            high_row.append(show(hi))
        minimum.append(low_row)
        maximum.append(high_row)
    return {"status": "feasible", "minimum": minimum, "maximum": maximum}
