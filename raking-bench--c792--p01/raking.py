"""Two-way marginal fitting with a support certificate for small tables."""

from decimal import Decimal, localcontext
from itertools import combinations
from sys import float_info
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


def support_cut(seed, rows, columns, exact=False):
    """A Hall cut certifies impossibility without fitting or using the truth."""
    add = sum if exact else fsum
    for size in range(1, len(rows) + 1):
        for chosen in combinations(range(len(rows)), size):
            reachable = [j for j in range(len(columns)) if any(seed[i][j] > 0 for i in chosen)]
            demand = add(rows[i] for i in chosen)
            capacity = add(columns[j] for j in reachable)
            if demand > capacity and (exact or capacity == 0 or demand-capacity > 16 * ulp(demand)):
                return {"rows": list(chosen), "reachable_columns": reachable, "demand": demand,
                        "capacity": capacity, "deficit": demand-capacity}
    return None


def rescale_lines(table, targets, wide):
    scaled = []
    for line, target in zip(table, targets):
        if target == 0:
            scaled.append([target] * len(line))
            continue
        mass = sum(line) if wide else fsum(line)
        if mass == 0:
            raise ValueError("positive target has no representable weight on its support")
        fractions = [x / mass for x in line]
        if not wide and any(x and ratio < float_info.min for x, ratio in zip(line, fractions)):
            raise ArithmeticError("cell ratio requires an extended exponent range")
        values = [ratio * target for ratio in fractions]
        if any(x and not y for x, y in zip(line, values)):
            raise ArithmeticError("scaling underflows a positive cell")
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
    table, row_targets, column_targets = check_inputs(seed, rows, columns)
    integral = all(type(x) is int for x in [*rows, *columns])
    if integral and sum(rows) != sum(columns):
        raise ValueError("integer row and column totals must agree exactly")
    cut = support_cut(table, rows, columns, exact=True) if integral else support_cut(table, row_targets, column_targets)
    if cut:
        return {"status": "infeasible", "cut": cut}
    try:
        return iterate(table, row_targets, column_targets, tolerance, max_sweeps, wide=False)
    except ArithmeticError:
        # Retry from the unmodified seed. A cell can be temporarily smaller
        # than binary64 and recover in the next column or row adjustment.
        with localcontext() as context:
            context.prec = 80
            wide_table = [[Decimal.from_float(x) for x in line] for line in table]
            return iterate(wide_table, list(map(Decimal.from_float, row_targets)),
                           list(map(Decimal.from_float, column_targets)), tolerance, max_sweeps, wide=True)


def iterate(table, rows, columns, tolerance, max_sweeps, wide):
    public_rows = list(map(float, rows))
    public_columns = list(map(float, columns))
    history = []
    for sweep in range(1, max_sweeps + 1):
        by_row = rescale_lines(table, rows, wide)
        by_col = rescale_lines(zip(*by_row), columns, wide)
        table = list(map(list, zip(*by_col)))
        public_table = [list(map(float, line)) for line in table] if wide else table
        error = margin_error(public_table, public_rows, public_columns)
        history.append(error)
        if sweep == 1:
            first = {"table": table, "error": error, "sweeps": 1}
        if error <= tolerance:
            break
    final = {"table": table, "error": error, "sweeps": sweep,
             "status": "converged" if error <= tolerance else "budget_exhausted"}
    if wide:
        for result in (first, final):
            binary_table = [list(map(float, line)) for line in result["table"]]
            if any(x and not y for line, out in zip(result["table"], binary_table) for x, y in zip(line, out)):
                raise ValueError("positive fitted cell lies below the binary64 output range")
            result["table"] = binary_table
    return {"status": "evaluated", "one_sweep": first, "ipf": final, "error_by_sweep": history}


def total_variation(a, b):
    """Compare probability distributions even when the tables use different units."""
    ma = fsum(map(fsum, a))
    mb = fsum(map(fsum, b))
    return 0.5 * fsum(abs(x/ma - y/mb) for ar, br in zip(a, b) for x, y in zip(ar, br))
