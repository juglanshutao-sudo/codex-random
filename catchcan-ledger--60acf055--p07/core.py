"""Equal-area spatial sampling, with exact fractional membership at a tie."""
from collections import Counter
from fractions import Fraction


def low_group(depths, divisor):
    """Return dry-group mean and each distinct depth's per-can membership."""
    if not depths or divisor not in (2, 4):
        raise ValueError("a nonempty sample and a quarter or half are required")
    target = Fraction(len(depths), divisor)
    remaining = target
    weighted_sum = 0
    weights = {}
    for depth, count in sorted(Counter(depths).items()):
        mass = min(remaining, count)
        weights[depth] = Fraction(mass, count)
        weighted_sum += depth * mass
        remaining -= mass
    return weighted_sum / target, weights
