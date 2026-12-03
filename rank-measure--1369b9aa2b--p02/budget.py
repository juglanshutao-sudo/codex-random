"""Integer-budget strict-improvement threshold for theoretical balanced ranked sets."""
from fractions import Fraction


def cost_boundary(k, budget, assay, equal_ratio):
    n_srs = budget // assay
    if equal_ratio is None:
        return None
    if k == 1:
        return {"status":"identical_design", "favorable_prices":None}
    # Strictly better iff k * cycles > R * n_srs. Every price is nonnegative.
    required = (n_srs * equal_ratio) // k + 1
    max_price = (budget / required - k * assay) / (k*k)
    if max_price < 0:
        return {"status":"no_strict_advantage", "min_cycles":required, "favorable_prices":None}
    return dict(status="strict_advantage", min_cycles=required,
                favorable_prices={"min":0, "max":float(max_price), "max_fraction":str(max_price),
                                  "min_inclusive":True, "max_inclusive":True})


def uniform_mse_ratio(k, probability):
    return 1 - (1 - Fraction(str(probability)))**2 * Fraction(k - 1, k + 1)
