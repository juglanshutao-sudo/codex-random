"""An interval-directed Stern–Brocot search using maximal quotient jumps."""
from fractions import Fraction
from math import ceil, floor

from intervals import SCHEMA


def solve(interval):
    low, high = interval.low, interval.high
    runs = []
    doc = {"format": SCHEMA, "interval": str(interval), "runs": runs}
    if low == high and not (interval.left_closed and interval.right_closed):
        return dict(doc, result=None, proof={"kind": "empty"})

    first = ceil(low) if interval.left_closed else floor(low) + 1
    last = floor(high) if interval.right_closed else ceil(high) - 1
    if first <= last:
        witness = max(first, min(last, 0))
        result = {"witness": str(witness), "denominator": "1",
                  "numerators": [str(first), str(last)]}
        return dict(doc, result=result, proof={"kind": "integers"})

    a, b = floor(low), 1
    c, d = a + 1, 1
    while True:
        candidate = Fraction(a + c, b + d)
        if candidate < low or (candidate == low and not interval.left_closed):
            # Last lower bound satisfying (a + k*c)/(b + k*d) < low.
            # Equality is allowed when the endpoint is excluded.
            gap = low.numerator*b - low.denominator*a
            step = low.denominator*c - low.numerator*d
            k = (gap - int(interval.left_closed)) // step
            a, b = a + k*c, b + k*d
            runs.append(["lower", str(k)])
        elif candidate > high or (candidate == high and not interval.right_closed):
            gap = high.denominator*c - high.numerator*d
            step = high.numerator*b - high.denominator*a
            k = (gap - int(interval.right_closed)) // step
            c, d = c + k*a, d + k*b
            runs.append(["upper", str(k)])
        else:
            result = {"witness": str(candidate), "denominator": str(b + d),
                      "numerators": [str(a + c), str(a + c)]}
            proof = {"kind": "farey", "lower": str(Fraction(a, b)), "upper": str(Fraction(c, d))}
            return dict(doc, result=result, proof=proof)
