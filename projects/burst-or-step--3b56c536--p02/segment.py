"""Exact finite-grid optimal partitioning with a common minimum segment length."""
import math


def number(value, field):
    if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
        raise ValueError(f"{field} must contain finite numbers")
    return value


def integer(value, field, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return value


def vector(values, field):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{field} must be a nonempty JSON array")
    return [number(value, field) for value in values]


def fit(samples, levels, penalty, min_length=1, cap=None):
    samples = vector(samples, "samples")
    grid = sorted(set(vector(levels, "levels")))
    integer(min_length, "min_length", 1)
    if min_length > len(samples):
        raise ValueError("record shorter than min_length")
    if number(penalty, "penalty") < 0:
        raise ValueError("penalty must be nonnegative")
    if cap is not None and number(cap, "cap") <= 0:
        raise ValueError("cap must be positive, in squared-signal units")

    # Binary integers/floats are exact dyadics. A common denominator lets
    # prefix differences preserve small losses even after very large spikes.
    xy_den = max(v.as_integer_ratio()[1] for v in samples + grid)
    def scaled(v, den):
        num, div = v.as_integer_ratio()
        return num * (den // div)

    cost_den = max(xy_den**2, penalty.as_integer_ratio()[1],
                   cap.as_integer_ratio()[1] if cap is not None else 1)
    mul = cost_den // xy_den**2
    cut_cost = scaled(penalty, cost_den)
    bound = scaled(cap, cost_den) if cap is not None else None
    data = [scaled(v, xy_den) for v in samples]
    prefix = []
    for level in grid:
        location = scaled(level, xy_den)
        column = [0]
        for x in data:
            loss = (x - location)**2 * mul
            column.append(column[-1] + (min(bound, loss) if bound is not None else loss))
        prefix.append(column)

    n = len(data)
    scores = [None] * (n+1)
    # Initial negative penalty cancels the charge for the first segment.
    scores[0] = (-cut_cost, 0)
    back = [None] * (n+1)
    best_start = [None] * len(grid)
    for end in range(min_length, n+1):
        start = end - min_length
        winner = None
        for k, column in enumerate(prefix):
            if scores[start] is not None:
                score, nsegments = scores[start]
                option = (score + cut_cost - column[start], nsegments + 1, start)
                if best_start[k] is None or option < best_start[k]:
                    best_start[k] = option
            offset, nsegments, left = best_start[k]
            candidate = (offset + column[end], nsegments, left, k)
            if winner is None or candidate < winner:
                winner = candidate
        scores[end] = winner[:2]
        back[end] = winner[2:]

    segments = []
    end = n
    while end:
        start, k = back[end]
        segments.append({"start": start, "stop": end, "level": grid[k]})
        end = start
    segments.reverse()
    try:
        objective = scores[n][0] / cost_den
    except OverflowError:
        raise ValueError("optimal objective exceeds the JSON float range") from None
    if scores[n][0] > 0 and objective == 0:
        raise ValueError("positive optimal objective would underflow the JSON float range")
    return {"objective": objective, "cuts": [s["start"] for s in segments[1:]],
            "segments": segments}


def match(cuts, truth, tolerance):
    """Maximize number of ordered pairs, then minimize total absolute error."""
    integer(tolerance, "tolerance")
    # Ground truth is short in this study. Keep the chosen pairs for audit.
    previous = [(0, 0, ())] * (len(truth)+1)
    for cut in sorted(cuts):
        row = [(0, 0, ())]
        for j, ref in enumerate(sorted(truth), 1):
            candidates = [row[-1], previous[j]]
            if abs(cut-ref) <= tolerance:
                neg_count, error, pairs = previous[j-1]
                candidates.append((neg_count-1, error+abs(cut-ref), pairs+((cut,ref),)))
            row.append(min(candidates))
        previous = row
    return previous[-1][2]
