"""One pass of Aitken's delta-squared transform on three exact numbers."""
from fractions import Fraction


def exact_fold(a, b, c):
    """Return an exact rational or None for a singular triple."""
    a, b, c = map(Fraction, (a, b, c))
    step = b - a
    curvature = (c - b) - step
    if not curvature:
        return None
    return a - step * step / curvature


if __name__ == "__main__":
    for triple in [("2", "3/2", "5/4"), ("1", "2", "3")]:
        result = exact_fold(*triple)
        print(" ".join(triple), "=>", result if result is not None else "singular")
