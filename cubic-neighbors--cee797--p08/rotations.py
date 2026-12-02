"""Passive Bunge orientations and disorientation for the cubic proper group."""
from itertools import combinations, product
from math import asin, cos, degrees, dist, sin, sqrt


def bunge(phi1, middle, phi2):
    # qz(-phi2) qx(-middle) qz(-phi1), scalar first, Hamilton multiplication.
    half_sum = (phi1 + phi2) / 2
    half_diff = (phi1 - phi2) / 2
    c, s = cos(middle / 2), sin(middle / 2)
    return c*cos(half_sum), -s*cos(half_diff), -s*sin(half_diff), -c*sin(half_sum)


def relative(a, b):
    # b * conjugate(a), from the crystal frame at a to the frame at b
    w, x, y, z = b
    v, i, j, k = a
    return (w*v+x*i+y*j+z*k, x*v-w*i-y*k+z*j,
            y*v-w*j-z*i+x*k, z*v-w*k-x*j+y*i)


def cubic_group():
    # The signed permutation rotations of the cube, written once modulo q ~ -q.
    axes = [tuple(float(i == j) for i in range(4)) for j in range(4)]
    body = [(0.5, *v) for v in product((-0.5, 0.5), repeat=3)]
    half = sqrt(0.5)
    face_edge = []
    for i, j in combinations(range(4), 2):
        for sign in (-1, 1):
            q = [0.] * 4
            q[i], q[j] = half, sign * half
            face_edge.append(tuple(q))
    return tuple(axes + body + face_edge)


GROUP = cubic_group()


def disorientation(a, b):
    q = relative(a, b)
    # The angle is the minimum chord distance to +/- each group rotation.
    # First maximize the dot product, then use the chord to retain tiny angles.
    w, x, y, z = q
    best = -1
    for s in GROUP:
        dot = w*s[0] + x*s[1] + y*s[2] + z*s[3]
        if abs(dot) > best:
            best, target, sign = abs(dot), s, (1 if dot >= 0 else -1)
    chord = dist(q, [v*sign for v in target])
    return degrees(4 * asin(min(1, chord / 2)))
