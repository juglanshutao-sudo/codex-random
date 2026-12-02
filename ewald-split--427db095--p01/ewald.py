"""Spherical-shell Ewald ledger for the periodic eight-ion NaCl cell."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from itertools import product
import json
from math import erfc, exp, fsum, isfinite, pi, sqrt

REFERENCE = 1.7475645946331821906


@lru_cache(maxsize=32)
def shells(radius):
    """Count all signed, nonzero integer vectors in a closed sphere."""
    counts = Counter()
    coords = range(-int(radius), int(radius) + 1)
    for x, y, z in product(coords, repeat=3):
        square = x*x + y*y + z*z
        if square and sqrt(square) <= radius:
            counts[square] += 1
    return tuple(sorted(counts.items()))


@lru_cache(maxsize=1024)
def real_part(b, radius):
    groups = shells(radius)
    value = fsum(count * (-1)**n * erfc(b*sqrt(n))/sqrt(n) for n, count in groups)
    return 4*value, sum(count for _, count in groups)


@lru_cache(maxsize=1024)
def reciprocal_part(b, radius):
    groups = shells(radius)
    # Three odd squares sum to 3 mod 8; only these h have |S(h)|^2=64.
    active = [(n, count) for n, count in groups if n % 8 == 3]
    value = fsum(count * exp(-pi*pi*n/(4*b*b))/n for n, count in active)
    return (16*value/pi, sum(count for _, count in groups),
            sum(count for _, count in active))


@dataclass(frozen=True)
class Ledger:
    length: float
    b: float
    R: float
    K: float
    real_vectors: int
    k_vectors: int
    nonextinct_k_vectors: int
    cost: int
    U_real: float
    U_k: float
    U_self: float
    U_cell: float
    M: float
    absolute_error: float
    delta_M_real: float
    delta_M_k: float
    sum_absolute_tails: float


def evaluate(length, b, real, reciprocal):
    for name, value, low, high in (("length", length, 1e-9, 1e9), ("b", b, .5, 3),
                                   ("R", real, 0, 24), ("K", reciprocal, 0, 24)):
        if not isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} must be finite and in [{low}, {high}]")
    d = length/2
    u_r, visited_r = real_part(b, real)
    u_k, visited_k, active_k = reciprocal_part(b, reciprocal)
    u_self = -8*b/sqrt(pi)
    reduced = fsum((u_r, u_k, u_self))
    m = -reduced/4
    control_radius = max(18, real, reciprocal)
    delta_r = -(u_r - real_part(b, control_radius)[0])/4
    delta_k = -(u_k - reciprocal_part(b, control_radius)[0])/4
    return Ledger(length, b, real, reciprocal, visited_r, visited_k, active_k,
                  visited_r + visited_k, u_r/d, u_k/d, u_self/d, reduced/d, m,
                  abs(m-REFERENCE), delta_r, delta_k, abs(delta_r) + abs(delta_k))


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--length", type=float, default=2, help="cubic cell edge L, d=L/2")
    ap.add_argument("--b", type=float, default=1.3, help="dimensionless screening αd (0.5–3)")
    ap.add_argument("--real", type=float, default=3, help="sphere radius R=r_cut/d (0–24)")
    ap.add_argument("--reciprocal", type=float, default=3, help="sphere K=k_cut L/(2π) (0–24)")
    args = ap.parse_args()
    try:
        print(json.dumps(asdict(evaluate(args.length, args.b, args.real, args.reciprocal)),
                         indent=2, allow_nan=False))
    except ValueError as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
