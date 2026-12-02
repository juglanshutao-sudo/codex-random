"""Exact audit of one three-point extrapolation and its binary64 implementation."""
from collections import Counter
from fractions import Fraction as F
from math import isfinite

from delta import exact_fold

WINDOWS = (0, 1, 4, 12, 32, 60)
POWERS = (4, 12, 28, 44, 60)
PERTURBATIONS = (F(0),) + tuple(F(sign, 2**k) for k in (20, 40, 56) for sign in (-1, 1))


def certificate(triple, radius):
    """Absolute bound on changes to the transform inside a closed input box."""
    if radius < 0:
        raise ValueError("radius must be nonnegative")
    a, b, c = triple
    step = abs(b - a)
    curvature = abs((c - b) - (b - a))
    margin = curvature - 4 * radius
    if margin <= 0:
        return None
    numerator_change = 4 * radius * (step + radius)
    return radius + numerator_change / margin + 4 * radius * step**2 / (curvature * margin)


def binary_path(triple):
    """Return exact result on rounded inputs, binary64 result and its status."""
    try:
        a, b, c = map(float, triple)
    except OverflowError:
        return None, None, "input_overflow"
    rounded = exact_fold(a, b, c)
    step = b - a
    curvature = (c - b) - step
    if not isfinite(step) or not isfinite(curvature):
        return rounded, None, "arithmetic_overflow"
    if not curvature:
        return rounded, None, "singular"
    result = a - (step / curvature) * step
    if not isfinite(result):
        return rounded, None, "arithmetic_overflow"
    return rounded, F(result), "ok"


def difference(x, y):
    if x is None or y is None:
        return None
    return x - y


def analyze(clean, h, limit, radius=None):
    """Apply h only to the middle input. Omit the target if it is unknown."""
    a, b, c = map(F, clean)
    h = F(h)
    radius = abs(h) if radius is None else F(radius)
    observed = (a, b + h, c)
    clean_result = exact_fold(a, b, c)
    observed_result = exact_fold(*observed)
    rounded, binary, status = binary_path(observed)
    raw_error = abs(c - limit) if limit is not None else None
    fold_error = None if observed_result is None or limit is None else abs(observed_result - limit)
    error_factor = None if not raw_error or fold_error is None else fold_error / raw_error
    return {
        "a": a, "b": b, "c": c, "h": h, "observed_b": b + h, "limit": limit,
        "curvature": (c - observed[1]) - (observed[1] - a),
        "clean_result": clean_result, "observed_result": observed_result,
        "rounded_input_result": rounded, "binary_result": binary, "binary_status": status,
        "raw_error": raw_error, "fold_error": fold_error, "error_factor": error_factor,
        "measurement_shift": difference(observed_result, clean_result),
        "input_rounding_shift": difference(rounded, observed_result),
        "arithmetic_shift": difference(binary, rounded),
        "radius": radius, "perturbation_bound": certificate(observed, radius),
    }


def cases():
    yield "single", F(1, 2), F(0)
    yield "alternating", F(-1, 2), F(0)
    yield "double_positive", F(1, 2), F(1)
    yield "double_negative", F(1, 2), F(-1)
    for k in POWERS:
        yield f"pole_{k}", F(1, 2), F(-4, 9) + F(1, 2**k)
    yield "pole_exact", F(1, 2), F(-4, 9)


def grid():
    q = F(1, 4)
    for family, p, amplitude in cases():
        for n in WINDOWS:
            clean = tuple(1 + p**i + amplitude * q**i for i in range(n, n + 3))
            for h in PERTURBATIONS:
                yield {"family": family, "p": p, "q": q, "B": amplitude, "n": n,
                       **analyze(clean, h, F(1))}


def summarize(rows):
    rows = list(rows)
    single = [r for r in rows if r["family"] in ("single", "alternating") and not r["h"]]
    near = [r for r in rows if r["family"] in {f"pole_{k}" for k in POWERS if k >= 12}
            and r["n"] == 0 and not r["h"]]
    certified = [r for r in rows if r["perturbation_bound"] is not None
                 and r["measurement_shift"] is not None]
    checks = {
        "H1": [r["fold_error"] == 0 for r in single],
        "H2": [r["error_factor"] is not None and r["error_factor"] > 100 for r in near],
        "H3": [abs(r["measurement_shift"]) <= r["perturbation_bound"] for r in certified],
    }
    return {
        "rows": len(rows),
        "hypotheses": {key: {"tested": len(v), "passed": sum(v)} for key, v in checks.items()},
        "binary_status": dict(sorted(Counter(r["binary_status"] for r in rows).items())),
        "exact_observation_singular": sum(r["observed_result"] is None for r in rows),
        "no_certificate": sum(r["perturbation_bound"] is None for r in rows),
        "factor_undefined": sum(r["error_factor"] is None for r in rows),
        "rounding_created_pole": sum(r["observed_result"] is not None and
                                     r["rounded_input_result"] is None and
                                     r["binary_status"] != "input_overflow" for r in rows),
    }
