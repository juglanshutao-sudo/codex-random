"""Rational bounds for the best minimum marginal over arbitrary lotteries."""
from fractions import Fraction

TABLEAU_CELLS = 4096
PIVOT_LIMIT = 128


def primal_value(panels, probabilities, n):
    counts = [Fraction(0)] * n
    for panel, probability in zip(panels, probabilities, strict=True):
        for member in panel:
            counts[member] += probability
    return min(counts)


def dual_value(panels, prices):
    return max(sum(prices[i] for i in panel) for panel in panels)


def simplex(panels, n):
    """Solve max sum(y) subject to panel sums ≤1 with a slack-variable basis.

    The slack reduced costs at an optimum are the dual fractional-cover
    weights of committees. Normalizing the primal and dual solutions gives
    the two witnesses for the original maximin game.
    """
    m = len(panels)
    width = n + m + 1
    if (m+1) * width > TABLEAU_CELLS:
        return None
    tableau = [[Fraction(0)] * width for _ in range(m+1)]
    basis = list(range(n, n+m))
    for j,panel in enumerate(panels):
        for member in panel:
            tableau[j][member] = Fraction(1)
        tableau[j][n+j] = tableau[j][-1] = Fraction(1)
    obj = tableau[-1]
    obj[:n] = [Fraction(-1)] * n
    for step in range(PIVOT_LIMIT+1):
        enter = next((i for i,v in enumerate(obj[:-1]) if v < 0), None)
        if enter is None:
            total = obj[-1]
            prices = [Fraction(0)] * n
            for j,var in enumerate(basis):
                if var < n:
                    prices[var] = tableau[j][-1] / total
            lottery = [v/total for v in obj[n:n+m]]
            return lottery, prices
        if step == PIVOT_LIMIT:
            break
        # Bland's tie rule uses the leaving basic variable's index.
        candidates = [(row[-1]/row[enter], basis[j], j)
                      for j,row in enumerate(tableau[:-1]) if row[enter] > 0]
        leave = min(candidates)[2]
        pivot = tableau[leave][enter]
        normalized = [x/pivot for x in tableau[leave]]
        tableau[leave] = normalized
        for j,row in enumerate(tableau):
            if j != leave and row[enter]:
                factor = row[enter]
                for i,value in enumerate(normalized):
                    row[i] -= factor*value
        basis[leave] = enter
    return None


def bound(ids, panels, weights):
    n,m = len(ids), len(panels)
    b = sum(weights)
    finite = [Fraction(w,b) for w in weights]
    minimum = primal_value(panels,finite,n)
    covered = {i for panel in panels for i in panel}
    excluded = next((i for i in range(n) if i not in covered), None)
    if excluded is not None:
        lottery = finite
        prices = [Fraction(i == excluded) for i in range(n)]
    else:
        pair = simplex(panels,n)
        if pair is not None:
            lottery, prices = pair
        else:
            uniform = [Fraction(1,m)]*m
            lottery = uniform if primal_value(panels,uniform,n) > minimum else finite
            prices = [Fraction(1,n)]*n
    lo,hi = primal_value(panels,lottery,n), dual_value(panels,prices)
    if min(lottery) < 0 or min(prices) < 0 or sum(lottery) != 1 or sum(prices) != 1 or not minimum <= lo <= hi:
        raise ArithmeticError("连续机会见证未满足约束")
    return {"status":"exact" if lo == hi else "interval",
            "lottery":[str(w) for w in lottery],
            "person_weights":{key:str(w) for key,w in zip(ids,prices,strict=True)},
            "lower":str(lo),"upper":str(hi),
            "loss_lower":str(lo-minimum),"loss_upper":str(hi-minimum)}
