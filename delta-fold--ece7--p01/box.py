"""Probe independent perturbations to all three measurements with exact arithmetic."""
import argparse
from fractions import Fraction
from itertools import product
import json
from delta import exact_fold
from study import certificate


def envelope(triple, radius):
    """Exact image of a closed, pole-free cube under one rational transform."""
    a, b, c = triple
    if abs(a - 2*b + c) <= 4*radius:
        return {"status": "contains_singular_window"}
    low_b, high_b = b - radius, b + radius
    extrema = []
    for side in (-1, 1):
        x, z = a + side*radius, c + side*radius
        candidates = {low_b, high_b}
        candidates.update(v for v in (x, z) if low_b <= v <= high_b)
        values = [(exact_fold(x, y, z), (x, y, z)) for y in candidates]
        extrema.append((min if side < 0 else max)(values))
    (low, low_point), (high, high_point) = extrema
    return dict(status="bounded", minimum=low, maximum=high,
                minimum_at=low_point, maximum_at=high_point)


def stress(triple, radius):
    if radius < 0:
        raise ValueError("radius must be nonnegative")
    center = exact_fold(*triple)
    distances = []
    singular = 0
    levels = sorted({-radius, Fraction(0), radius})
    for shifts in product(levels, repeat=3):
        point = tuple(x + shift for x, shift in zip(triple, shifts))
        value = exact_fold(*point)
        if value is None:
            singular += 1
        elif center is not None:
            distances.append((abs(value - center), shifts))
    maximum, witness = max(distances, default=(None, None))
    bound = certificate(triple, radius)
    return dict(envelope=envelope(triple, radius), probes=len(levels)**3, singular_probes=singular, observed_max_shift=maximum,
                maximizing_shifts=witness, certified_bound=bound,
                observed_fraction_of_bound=maximum / bound if maximum is not None and bound else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs=3, type=Fraction)
    parser.add_argument("--radius", required=True, type=Fraction)
    args = parser.parse_args()
    try:
        print(json.dumps(stress(args.terms, args.radius), default=str, indent=2))
    except ValueError as exc:
        parser.error(str(exc))
