"""Finite clockwise contour sampling for real, strictly proper SISO loops."""
import cmath
import math
from dataclasses import dataclass

import numpy as np

from reference_count import exact_fallback


def coeff(values):
    a = np.array(values, dtype=float)
    if a.ndim != 1 or len(a) == 0 or not np.isfinite(a).all():
        raise ValueError("expected a nonempty list of finite real coefficients")
    return np.trim_zeros(a, "f")


@dataclass
class Loop:
    n: np.ndarray
    d: np.ndarray
    poles: np.ndarray

    @classmethod
    def build(cls, numerator, denominator):
        n, d = coeff(numerator), coeff(denominator)
        if not len(n) or not 2 <= len(d) <= 9 or len(n) >= len(d):
            raise ValueError("require nonzero numerator, strictly proper denominator degree 1..8")
        n, d = n / d[0], d / d[0]
        return cls(n, d, np.roots(d))


def horner(coeffs, x):
    out = 0
    for c in coeffs:
        out = out*x + c
    return out


def exterior_safe(loop, k, r):
    # Positive powers of 1/R: this strict bound also holds for every |s| >= R.
    d_tail = sum(abs(float(c)) * r**(-i) for i, c in enumerate(loop.d[1:], 1))
    offset = len(loop.d) - len(loop.n)
    n_tail = sum(abs(float(k*c)) * r**(-i) for i, c in enumerate(loop.n, offset))
    return d_tail + n_tail < 1 - 1e-12


def axis_frequency(polynomial):
    """Find a possible imaginary-axis root of a real polynomial, including repeats."""
    c = np.asarray(polynomial)[::-1]
    if c[0] == 0:
        return 0.0
    even = np.trim_zeros(c[::2] * (-1.)**np.arange(len(c[::2])), "b")
    odd = np.trim_zeros(c[1::2] * (-1.)**np.arange(len(c[1::2])), "b")
    parts = [v[::-1] for v in (even, odd) if len(v)]
    # A real root of multiplicity m is simple in the (m-1)th derivative.
    # Test projected candidates against BOTH original parity polynomials.
    # Separate relative scales prevent a small odd part from vanishing by normalization.
    probe = min(parts, key=len)
    for order in reversed(range(len(probe)-1)):
        for root in np.roots(np.polyder(probe, order)):
            q = float(root.real)
            if q > 0 and all(abs(horner(v, q)) <= 1e-12*horner(abs(v), q) for v in parts):
                return math.sqrt(q)
    return None


def boundary_frequency(loop, k):
    poly = np.polyadd(loop.d, k*loop.n)
    if abs(poly[-1]) <= 1e-13 * (abs(loop.d[-1]) + abs(k*loop.n[-1])):
        return 0.0
    return axis_frequency(poly)


class UnresolvedResponse(ArithmeticError):
    """Horner division is not reliable at this sampled point."""


def chord_distance(a, b):
    delta = b - a
    if delta == 0:
        return abs(a)
    t = min(1., max(0., -(a*delta.conjugate()).real / abs(delta)**2))
    return abs(a + t*delta)


def turn(a, b):
    if a == 0 or b == 0:
        return 0.
    return cmath.phase(b/a)


def pole_seeds(loop, low, high, count):
    # Open-loop poles locate possible rapid changes; no closed-loop roots are available.
    seeds = [0., low, high]
    for p in sorted(loop.poles, key=lambda p: (abs(p.real), p.imag)):
        if p.imag <= 0:
            continue
        for center in (p.imag, p.imag + abs(p.real), p.imag - abs(p.real)):
            if low < center < high and center not in seeds and len(seeds) < count:
                seeds.append(float(center))
    return seeds


def static_axis(seeds, low, high, count, response):
    interior = np.geomspace(low, high, count-len(seeds)+2)[1:-1]
    grid = set(seeds).union(interior)
    # Handle a supplied pole anchor coinciding exactly with an interior log node.
    while len(grid) < count:
        freq = sorted(w for w in grid if w > 0)
        left, right = max(zip(freq, freq[1:]), key=lambda pair: math.log(pair[1]/pair[0]))
        mid = math.sqrt(left)*math.sqrt(right)
        if not left < mid < right:
            raise ValueError("static frequency grid cannot provide distinct points")
        grid.add(mid)
    return [(w,response(1j*w)) for w in sorted(grid)]


def adaptive_axis(loop, low, high, count, response, *, anchors=True):
    seeds = pole_seeds(loop, low, high, count) if anchors else [0., low, high]
    base = np.geomspace(low, high, min(6, count-1))
    for w in base:
        if w not in seeds and len(seeds) < count:
            seeds.append(float(w))
    values = {w:response(1j*w) for w in sorted(seeds)}
    # Each newly sampled midpoint provides a bend estimate that follows its two children.
    bends = {}
    while len(values) < count:
        ordered = sorted(values)
        best = None
        for left, right in zip(ordered, ordered[1:]):
            a, b = values[left], values[right]
            span = math.log1p(right/low) - math.log1p(left/low)
            angle = abs(turn(a, b))
            proximity = min(3., 1./max(0.05, chord_distance(a,b)))
            rank = span*.55 + 2*angle + .9*bends.get((left,right), 0.) + proximity*min(1., angle+span*.1)
            mid = math.sqrt(left)*math.sqrt(right) if left else right/2
            if left < mid < right and (best is None or rank > best[0]):
                best = (rank, left, mid, right)
        if best is None:
            raise ValueError("frequency grid cannot resolve more distinct floating-point points")
        _, l, m, r = best
        a, b = values[l], values[r]
        c = values[m] = response(1j*m)
        bend = abs(turn(a,c) + turn(c,b) - turn(a,b))
        shape = abs(c - (a+b)/2) / max(abs(a), abs(b), abs(c), 1e-12)
        bends[l,m] = bends[m,r] = min(math.pi, bend + shape)
    return sorted(values.items())


METHODS = ("fixed", "anchored_static", "unanchored_adaptive", "adaptive")


def estimate(loop, gain, low, radius, budget, method):
    k, low, radius = map(float, (gain, low, radius))
    if not all(map(math.isfinite, (k, low, radius))) or not 0 < low < radius:
        raise ValueError("gain and band must be finite; require 0 < omega_min < radius")
    if type(budget) is not int or not 8 <= budget <= 10000 or method not in METHODS:
        raise ValueError(f"require integer budget 8..10000 and method from {METHODS}")
    poles = loop.poles
    p_count = int(sum(p.real > 0 for p in poles))
    result = dict(method=method, gain=k, budget=budget, evaluations=0, p=None,
                  w=None, z_raw=None, z_est=None, status="", boundary_omega=None, open_axis_omega=None,
                  max_step=None, min_sample=None, min_chord=None, turns_raw=None)

    axis = axis_frequency(loop.d)
    near_pole = next((p for p in poles if abs(p.real) <= 1e-10*max(abs(p), 1e-12)), None)
    if axis is not None or near_pole is not None:
        result["open_axis_omega"] = axis if axis is not None else abs(near_pole.imag)
        result["status"] = "open_axis_pole"
        return result, []
    result["p"] = p_count
    if not exterior_safe(loop, k, radius):
        result["status"] = "radius_unverified"
        return result, []
    crossing = boundary_frequency(loop, k)
    result["boundary_omega"] = crossing

    def response(s):
        result["evaluations"] += 1
        den = horner(loop.d, s)
        scale = horner(abs(loop.d), abs(s))
        if abs(den) <= 32*np.finfo(float).eps*scale:
            raise UnresolvedResponse
        value = 1 + k*horner(loop.n,s)/den
        if not cmath.isfinite(value):
            raise UnresolvedResponse
        return value

    arcs = max(2, min(12, budget//8))
    count = budget - arcs
    try:
        if method == "adaptive":
            axis = adaptive_axis(loop, low, radius, count, response)
        elif method == "unanchored_adaptive":
            axis = adaptive_axis(loop, low, radius, count, response, anchors=False)
        else:
            seeds = pole_seeds(loop, low, radius, count) if method == "anchored_static" else [0., low, radius]
            axis = static_axis(seeds, low, radius, count, response)
        pos = [("axis", 1j*f, complex(value)) for f, value in axis]
        for i in range(1, arcs+1):
            s = complex(radius) if i == arcs else radius*cmath.exp(1j*math.pi/2*(1-i/arcs))
            pos.append(("arc", s, complex(response(s))))
    except UnresolvedResponse:
        result["status"] = "response_unresolved"
        return result, []
    full = [(*v, False) for v in pos] + [(part,s.conjugate(),f.conjugate(),True)
                                           for part,s,f in pos[-2::-1]]
    steps = [turn(a[2], b[2]) for a,b in zip(full,full[1:])]
    turns = math.fsum(steps)/(2*math.pi)
    w = round(turns)
    d_chord = min(chord_distance(a[2], b[2]) for a,b in zip(full,full[1:]))
    d_node = min(abs(p[2]) for p in full)
    result.update(w=w, z_raw=p_count-w, max_step=max(map(abs, steps)),
                  turns_raw=turns, min_sample=d_node, min_chord=d_chord)
    if crossing is not None or d_node < 1e-10:
        result["status"] = "critical_point"
    elif result["max_step"] > 2.7 or d_chord < 1e-6 or p_count < w or abs(turns-w) > 1e-7:
        result["status"] = "budget_unresolved"
    else:
        result["z_est"] = p_count-w
        result["status"] = "stable" if p_count == w else "unstable"
    return result, full


def reference_result(loop, k):
    poly = np.polyadd(loop.d, k*loop.n)
    roots = np.roots(poly)
    derivative = np.polyder(poly)
    for r in roots:
        slope = abs(horner(derivative, r))
        # Independent caution for ill-conditioned roots of the full characteristic
        # polynomial: estimate sensitivity to coefficient-scale rounding.
        if slope == 0:
            return exact_fallback(poly)
        uncertainty = 32*np.finfo(float).eps * horner(abs(poly), abs(r)) / slope
        if abs(r.real) <= max(uncertainty, 1e-9*max(abs(r), 1e-12)):
            return exact_fallback(poly)
    return int(sum(r.real > 0 for r in roots)),"counted"


def reference(loop, k):
    """Backwards-compatible numeric reference; None is described by reference_result."""
    return reference_result(loop,k)[0]


def score(result, truth, reference_status="unknown"):
    if result["status"] not in ("stable", "unstable"):
        return "undecided"
    if truth is None:
        return "wrong" if reference_status=="axis_boundary" else "unscored"
    return "correct" if result["z_est"] == truth else "wrong"
