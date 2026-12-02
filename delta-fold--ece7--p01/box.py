"""Probe independent perturbations to all three measurements with exact arithmetic."""
import argparse
from fractions import Fraction
from itertools import product
import json
from delta import exact_fold
from study import certificate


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
    return dict(probes=len(levels)**3, singular_probes=singular, observed_max_shift=maximum,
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
