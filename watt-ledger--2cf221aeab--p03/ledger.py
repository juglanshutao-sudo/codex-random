"""Exact one-quantum apportionment with irrevocable, eligibility-constrained awards."""
from fractions import Fraction
from math import gcd, lcm


def prepare(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("expected 1..10000 periods as a JSON array")
    if not isinstance(rows[0], list) or not 1 <= len(rows[0]) <= 32:
        raise ValueError("expected 1..32 accounts per period")
    width = len(rows[0])
    scale = 1
    normalized = []
    for t, row in enumerate(rows, 1):
        if not isinstance(row, list) or len(row) != width:
            raise ValueError(f"period {t}: inconsistent account count")
        if any(type(v) is not int or not 0 <= v <= 10**9 for v in row):
            raise ValueError(f"period {t}: weights must be integers in [0,1000000000]")
        total = sum(row)
        if not total:
            raise ValueError(f"period {t}: at least one account must be eligible")
        divisor = gcd(*row)
        normalized.append([v // divisor for v in row])
        scale = lcm(scale, total // divisor)
        if scale.bit_length() > 4096:
            raise ValueError("common denominator exceeds the 4096-bit exact arithmetic budget")
    shares = []
    for row in normalized:
        unit = scale // sum(row)
        shares.append([v * unit for v in row])
    return scale, shares


def online(shares, scale, carry):
    balance = [0] * len(shares[0])
    path = []
    for row in shares:
        balance = [b + w for b, w in zip(balance, row)]
        candidates = (i for i, w in enumerate(row) if w)
        winner = max(candidates, key=(balance if carry else row).__getitem__)
        balance[winner] -= scale
        path.append(winner)
    return tuple(path)


def replay(shares, scale, path, trace=False):
    width = len(shares[0])
    if len(path) != len(shares):
        raise ValueError("award path length differs from input")
    totals, ideal = [0] * width, [0] * width
    peak, witness = -1, None
    steps = []
    def fmt(value):
        return str(Fraction(value, scale))
    for t, (row, winner) in enumerate(zip(shares, path), 1):
        if type(winner) is not int or not 0 <= winner < width or row[winner] == 0:
            raise ValueError(f"period {t}: ineligible award")
        totals[winner] += 1
        ideal = [p + w for p, w in zip(ideal, row)]
        errors = [n * scale - p for n, p in zip(totals, ideal)]
        for i, err in enumerate(errors):
            if abs(err) > peak:
                peak = abs(err)
                witness = {"period": t, "account": i, "allocated": totals[i],
                           "ideal": fmt(ideal[i]), "signed_error": fmt(err)}
        if trace:
            steps.append({"period": t, "award": winner, "allocated": totals.copy(),
                          "ideal": list(map(fmt, ideal)), "signed_errors": list(map(fmt, errors))})
    result = {"peak_Wh": fmt(peak), "first_worst": witness, "totals": totals}
    if trace:
        result["trace"] = steps
    return result


def offline(shares, scale, limit=150000):
    """Bellman minimax DP on reachable cumulative counts with predecessor witnesses."""
    width = len(shares[0])
    zero = (0,) * width
    # The debt policy exhibits a feasible upper bound. A prefix that
    # already exceeds it cannot belong to a minimax-optimal path.
    feasible = online(shares, scale, True)
    upper = Fraction(replay(shares, scale, feasible)["peak_Wh"]) * scale
    upper = int(upper)
    scores = {zero: 0}
    layers = []
    ideal = [0] * width
    visits = 0
    for t, row in enumerate(shares, 1):
        eligible = [i for i, w in enumerate(row) if w]
        visits += len(scores) * len(eligible)
        if visits > limit:
            raise ValueError(f"offline limit of {limit} transitions exceeded at period {t}; use --online-only")
        ideal = [p + w for p, w in zip(ideal, row)]
        next_scores, parents = {}, {}
        for state, prior in scores.items():
            for i in eligible:
                dest = list(state)
                dest[i] += 1
                dest = tuple(dest)
                cost = max(prior, max(abs(n * scale - q) for n, q in zip(dest, ideal)))
                if cost > upper:
                    continue
                if dest not in next_scores or cost < next_scores[dest]:
                    next_scores[dest] = cost
                    parents[dest] = i
        layers.append(parents)
        scores = next_scores
    state = min(scores, key=scores.__getitem__)
    optimum = Fraction(scores[state], scale)
    path = []
    for parents in reversed(layers):
        i = parents[state]
        path.append(i)
        prev = list(state)
        prev[i] -= 1
        state = tuple(prev)
    return optimum, tuple(reversed(path)), visits
