"""Two-way marginal fitting with a support certificate for small tables."""

from itertools import combinations
from math import fsum, isfinite, ulp


def checked_vector(values, name):
    if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 12:
        raise ValueError(f"{name} must be an array of 1 to 12 numbers")
    if any(type(x) not in (int, float) or not isfinite(x) or x < 0 for x in values):
        raise ValueError(f"{name} must contain finite nonnegative numbers")
    return list(map(float, values))


def check_inputs(seed, rows, columns):
    rows = checked_vector(rows, "rows")
    columns = checked_vector(columns, "columns")
    if not isinstance(seed, (list, tuple)) or len(seed) != len(rows):
        raise ValueError("seed must have one row per row target")
    seed = [checked_vector(row, "seed row") for row in seed]
    if any(len(row) != len(columns) for row in seed):
        raise ValueError("each seed row must have one entry per column target")
    total = fsum(rows)
    other = fsum(columns)
    if not total or not other or abs(total-other) > 8 * ulp(max(total, other)):
        raise ValueError("row and column totals must agree and be positive")
    return seed, rows, columns


def support_cut(seed, rows, columns):
    """A Hall cut certifies impossibility without fitting or using the truth."""
    for size in range(1, len(rows) + 1):
        for chosen in combinations(range(len(rows)), size):
            reachable = [j for j in range(len(columns)) if any(seed[i][j] > 0 for i in chosen)]
            demand = fsum(rows[i] for i in chosen)
            capacity = fsum(columns[j] for j in reachable)
            if demand > capacity and (capacity == 0 or demand-capacity > 16 * ulp(demand)):
                return {"rows": list(chosen), "reachable_columns": reachable, "demand": demand,
                        "capacity": capacity, "deficit": demand-capacity}
    return None


def rescale_lines(table, targets):
    scaled = []
    for line, target in zip(table, targets):
        if target == 0:
            scaled.append([0.0] * len(line))
            continue
        mass = fsum(line)
        if mass == 0:
            raise ValueError("positive target has no representable weight on its support")
        values = [x / mass * target for x in line]
        if any(x and not y for x, y in zip(line, values)):
            raise ValueError("scaling underflows a positive cell; rescale the input")
        scaled.append(values)
    return scaled


def margins(table):
    return list(map(fsum, table)), list(map(fsum, zip(*table)))


def margin_error(table, rows, columns):
    r, c = margins(table)
    return max(abs(x-y) for x, y in zip(r+c, rows+columns)) / fsum(rows)


def compare(seed, rows, columns, tolerance=1e-10, max_sweeps=500):
    """Fit both budgets on identical inputs; fitted tables use original target units."""
    if not isfinite(tolerance) or not 0 < tolerance < 1:
        raise ValueError("tolerance must be strictly between zero and one")
    if type(max_sweeps) is not int or not 1 <= max_sweeps <= 100000:
        raise ValueError("max_sweeps must be an integer between 1 and 100000")
    table, rows, columns = check_inputs(seed, rows, columns)
    cut = support_cut(table, rows, columns)
    if cut:
        return {"status": "infeasible", "cut": cut}
    history = []
    for sweep in range(1, max_sweeps + 1):
        by_row = rescale_lines(table, rows)
        by_col = rescale_lines(zip(*by_row), columns)
        table = list(map(list, zip(*by_col)))
        error = margin_error(table, rows, columns)
        history.append(error)
        if sweep == 1:
            first = {"table": table, "error": error, "sweeps": 1}
        if error <= tolerance:
            break
    return {"status": "evaluated", "one_sweep": first,
            "ipf": {"table": table, "error": error, "sweeps": sweep,
                    "status": "converged" if error <= tolerance else "budget_exhausted"},
            "error_by_sweep": history}


def total_variation(a, b):
    """Compare probability distributions even when the tables use different units."""
    ma = fsum(map(fsum, a))
    mb = fsum(map(fsum, b))
    return 0.5 * fsum(abs(x/ma - y/mb) for ar, br in zip(a, b) for x, y in zip(ar, br))
