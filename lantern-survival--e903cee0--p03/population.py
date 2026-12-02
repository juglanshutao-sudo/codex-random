"""Probability limit of product-limit RMST and standardization in the two-class model."""
from fractions import Fraction as F


# In this model the observation schedule and failure time are independent within class.
STAY_AFTER_DAY3 = {
    "full": (F(1), F(1)), "day12": (F(1), F(1)),
    "independent": (F(1, 2), F(1, 2)), "fragile_early": (F(1, 5), F(4, 5)),
    "durable_early": (F(4, 5), F(1, 5)),
}


def population_curve(regime, horizon=12):
    if regime not in STAY_AFTER_DAY3 or not 1 <= horizon <= 12:
        raise ValueError("oracle requires a study regime and horizon from 1 to 12")
    rates = (F(35, 100), F(6, 100))
    survival, pooled_area, standardized_area = F(1), F(0), F(0)
    for day in range(1, horizon + 1):
        alive = [(1 - p) ** (day - 1) for p in rates]
        retention = STAY_AFTER_DAY3[regime] if day > 3 else (F(1), F(1))
        risk = [s * retained / 2 for s, retained in zip(alive, retention)]
        hazard = sum(w * p for w, p in zip(risk, rates)) / sum(risk)
        pooled_area += survival
        standardized_area += sum(alive) / 2
        yield dict(regime=regime, horizon=day, fragile_risk_mass=float(risk[0]),
                   durable_risk_mass=float(risk[1]), hazard=float(hazard),
                   pooled_limit=float(pooled_area), class_standardized=float(standardized_area),
                   limiting_bias=float(pooled_area - standardized_area))
        survival *= 1 - hazard
