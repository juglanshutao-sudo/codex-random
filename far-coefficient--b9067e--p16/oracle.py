"""Characteristic-polynomial witness for a linear recurrence, over Z/mZ."""


def weights_at(coefficients, index, modulus):
    """Return x**index modulo x**d - sum(c[j-1]*x**(d-j)), low power first."""
    order = len(coefficients)
    weights = [1] + [0] * (order - 1)
    # Read high bits first. Each bit doubles the exponent, then may add one.
    for bit in format(index, "b") if index else ():
        squared = [0] * (2 * order - 1)
        for i, left in enumerate(weights):
            for j, right in enumerate(weights):
                squared[i + j] += left * right
        if bit == "1":
            squared.insert(0, 0)
        # Monic characteristic polynomial: replace x**k by sum c_j x**(k-j).
        for power in range(len(squared) - 1, order - 1, -1):
            lead = squared[power] % modulus
            for lag, factor in enumerate(coefficients, 1):
                squared[power - lag] += lead * factor
        weights = [v % modulus for v in squared[:order]]
    return weights
