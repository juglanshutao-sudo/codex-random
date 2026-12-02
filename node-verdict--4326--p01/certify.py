"""Enclose the *continuous* Lebesgue constant for mathematically equispaced nodes."""
import argparse
import heapq
import json
from fractions import Fraction
from math import comb, prod


def controls(degree, interval):
    """Bernstein controls of the Lebesgue polynomial on [k,k+1] in node units."""
    power = [Fraction(0)] * (degree + 1)
    for j in range(degree + 1):
        others = [i for i in range(degree + 1) if i != j]
        denominator = prod(j - i for i in others)
        # No cardinal polynomial changes sign inside this open node interval.
        mid_numerator = prod(2 * interval + 1 - 2 * i for i in others)
        sign = 1 if mid_numerator * denominator > 0 else -1
        coefficients = [1]
        for i in others:
            shift = interval - i
            coefficients = ([shift * coefficients[0]] +
                            [a + shift * b for a, b in zip(coefficients, coefficients[1:])] +
                            [coefficients[-1]])
        for h, coefficient in enumerate(coefficients):
            power[h] += Fraction(sign * coefficient, denominator)
    return tuple(sum(power[h] * Fraction(comb(r, h), comb(degree, h))
                     for h in range(r + 1)) for r in range(degree + 1))


def bisect(values):
    """Exact de Casteljau subdivision at 1/2, preserving the polynomial."""
    left, right = [], []
    while values:
        left.append(values[0])
        right.append(values[-1])
        values = [(a + b) / 2 for a, b in zip(values, values[1:])]
    return tuple(left), tuple(reversed(right))


def enclosure(degree, tolerance=Fraction(1, 1_000_000)):
    if type(degree) is not int or not 1 <= degree <= 24 or tolerance <= 0:
        raise ValueError("degree must be 1–24 and tolerance must be positive")
    heap = []
    lower, witness = Fraction(1), Fraction(0)
    for interval in range(degree):
        values = controls(degree, interval)
        heapq.heappush(heap, (-max(values), Fraction(interval), Fraction(interval + 1), values))
    steps = 0
    while -heap[0][0] - lower > tolerance:
        _, start, stop, values = heapq.heappop(heap)
        center = (start + stop) / 2
        left, right = bisect(values)
        if left[-1] > lower:
            lower, witness = left[-1], center
        for a, b, part in ((start, center, left), (center, stop, right)):
            heapq.heappush(heap, (-max(part), a, b, part))
        steps += 1
    return lower, -heap[0][0], 2 * witness / degree - 1, steps


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("degree", type=int, choices=range(1, 25), metavar="1..24")
    degree = parser.parse_args().degree
    low, high, x, steps = enclosure(degree)
    print(json.dumps(dict(degree=degree, layout="exact equispaced", lower=str(low),
                          upper=str(high), witness_x=str(x), subdivisions=steps,
                          approximate=[float(low), float(high)]), indent=2))
