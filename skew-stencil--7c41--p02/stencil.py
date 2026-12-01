"""First derivatives of measured numbers, evaluated on their actual binary64 coordinates."""
from fractions import Fraction
from math import fsum, isfinite, prod


def weights(nodes, target):
    """Differentiate the Lagrange basis over exact dyadic input coordinates."""
    if not 2 <= len(nodes) <= 12:
        raise ValueError("provide 2 through 12 nodes")
    if not all(map(isfinite, [target, *nodes])):
        raise ValueError("coordinates must be finite")
    if len(set(nodes)) != len(nodes):
        raise ValueError("nodes coincide after binary64 conversion")
    offsets = [Fraction(x) - Fraction(target) for x in nodes]
    result = []
    for j, xj in enumerate(offsets):
        others = offsets[:j] + offsets[j + 1:]
        denominator = prod(xj - xi for xi in others)
        numerator = sum(prod(-xk for k, xk in enumerate(others) if k != i)
                        for i in range(len(others)))
        result.append(numerator / denominator)
    return result


def apply_weights(coefficients, values):
    """Use compensated summation after subtracting the central sample value."""
    if len(coefficients) != len(values) or not all(map(isfinite, values)):
        raise ValueError("one finite value is required for each node")
    anchor = values[len(values) // 2]
    try:
        result = fsum(float(w) * (v - anchor) for w, v in zip(coefficients, values))
        if isfinite(result):
            return result
    except (ArithmeticError, ValueError):
        pass
    # Overflow in centering or individual terms can cancel in the exact sum.
    exact = sum(w * Fraction(v) for w, v in zip(coefficients, values))
    try:
        return float(exact)
    except OverflowError as exc:
        raise ValueError("the derivative exceeds binary64 range") from exc


def inspect(nodes, target, values, epsilon):
    if not isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and nonnegative")
    w = weights(nodes, target)
    value = apply_weights(w, values)
    exact = sum(a * Fraction(v) for a, v in zip(w, values))
    dx = [Fraction(x) - Fraction(target) for x in nodes]
    moments = [sum(a * d**k for a, d in zip(w, dx)) for k in range(len(w))]
    gain = sum(map(abs, w))
    return {
        "nodes": nodes, "target": target, "values": values, "weights": list(map(float, w)),
        "exact_weights": list(map(str, w)), "exact_moments": list(map(str, moments)),
        "estimate": value, "fp_evaluation_error": float(Fraction(value) - exact),
        "l1_gain": float(gain), "epsilon": epsilon,
        "data_error_bound": float(Fraction(epsilon) * gain),
        "extrapolation": target < min(nodes) or target > max(nodes),
    }
