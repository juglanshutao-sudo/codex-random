"""Affine symmetry evidence for the equal-site, ideal diamond reference only.

Points and translations are integers in eighths of the conventional cubic cell.
Matrices below are signed permutations, represented by their output rows.
"""
from functools import lru_cache
from itertools import permutations, product

POINTS = frozenset({(0,0,0),(0,4,4),(4,0,4),(4,4,0),
                    (2,2,2),(2,6,6),(6,2,6),(6,6,2)})


def rotate(rows, point):
    return tuple((1 if axis > 0 else -1) * point[abs(axis)-1] for axis in rows)


def transform(rows, shift, point):
    return tuple((x+t) % 8 for x, t in zip(rotate(rows, point), shift))


@lru_cache(maxsize=1)
def operations():
    accepted = []
    # The origin belongs to POINTS, so its image restricts translation candidates.
    for axes in permutations((1,2,3)):
        for signs in product((1,-1), repeat=3):
            rows = tuple(i*s for i, s in zip(axes, signs))
            for shift in sorted(POINTS):
                if {transform(rows, shift, p) for p in POINTS} == POINTS:
                    accepted.append((rows, shift))
    return tuple(accepted)


def little_group(g):
    # For orthogonal R, R^T g = g iff R g = g.
    for rows, t in operations():
        if rotate(rows, g) == tuple(g):
            yield rows, t, sum(h*n for h, n in zip(g, t)) % 8


def orbit(seed):
    return sorted({transform(r, t, seed) for r, t in operations()})


def eighth_amplitude(g, points):
    """Exact coefficients of 1,z,z²,z³ for z=exp(i*pi/4), using z⁴=-1."""
    buckets = [0]*8
    for p in points:
        buckets[sum(a*b for a, b in zip(p, g)) % 8] += 1
    return tuple(buckets[j] - buckets[j+4] for j in range(4))


def show(g):
    ops = list(little_group(g))
    restrictive = [(r,t,k) for r,t,k in ops if k]
    print("\nEqual-site diamond symmetry (ideal scalar density, single scattering)")
    print(f"conventional-cell operations {len(operations())}; fix hkl {len(ops)}")
    if restrictive:
        r, t, k = restrictive[0]
        print(f"symmetry-forced zero: signed axes {r}, shift {t}/8, phase exp(2πi·{k}/8)")
    else:
        print("no systematic zero from the hkl stabilizer")
    coeff = eighth_amplitude(g, orbit((1,1,1)))
    print(f"bond-midpoint orbit F: {coeff}, coefficients of (1,z,z²,z³), z=exp(iπ/4)")
