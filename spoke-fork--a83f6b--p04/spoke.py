"""Uniform tensioned-beam forward models and pinned inverse. SI units throughout."""
import argparse
import json
import math

import numpy as np
from scipy.linalg import eigh


def properties(diameter):
    return 7850 * np.pi * diameter**2 / 4, 200e9 * np.pi * diameter**4 / 64


def frequencies(length, mu, tension, rigidity, modes):
    k = np.pi * np.asarray(modes) / length
    return np.sqrt((tension * k**2 + rigidity * k**4) / mu) / (2 * np.pi)


def fit(length, mu, modes, hz):
    modes = np.asarray(modes, dtype=float)
    hz = np.asarray(hz, dtype=float)
    if not all(math.isfinite(v) and v > 0 for v in (length, mu)):
        raise ValueError('length and mass per unit length must be finite and positive')
    if modes.ndim != 1 or modes.shape != hz.shape or len(modes) < 2:
        raise ValueError('supply at least two distinct mode/frequency pairs')
    if (not np.all(np.isfinite(modes)) or np.any(modes < 1) or
            np.any(modes != np.floor(modes)) or len(np.unique(modes)) != len(modes)):
        raise ValueError('mode indices must be distinct positive integers')
    if not np.all(np.isfinite(hz)) or np.any(hz <= 0):
        raise ValueError('frequencies must be finite and positive')
    # Center x to separate intercept and slope. y has units of newtons.
    x = modes**2
    y = 4 * mu * length**2 * (hz / modes)**2
    x_centered = x - x.mean()
    slope = np.dot(x_centered, y - y.mean()) / np.dot(x_centered, x_centered)
    tension = y.mean() - slope * x.mean()
    rigidity = slope * length**2 / np.pi**2
    fitted_y = tension + slope * x
    residual = (np.max(np.abs(np.sqrt(fitted_y / y) - 1))
                if np.all(fitted_y >= 0) else None)
    return tension, rigidity, residual


def fem_frequencies(length, mu, tension, rigidity, elements, support):
    """Hermite weak-form assembly, two independent DOFs per node (w, dw/dx)."""
    if support not in ('pinned', 'left_clamped', 'both_clamped') or elements < 4:
        raise ValueError('invalid support type or too few finite elements')
    h = length / elements
    mass = np.zeros((4, 4))
    stiffness = np.zeros((4, 4))
    points, weights = np.polynomial.legendre.leggauss(4)
    for xi, weight in zip((points + 1) / 2, weights * h / 2):
        r = xi
        N = np.array([1-3*r**2+2*r**3, h*(r-2*r**2+r**3),
                      3*r**2-2*r**3, h*(-r**2+r**3)])
        Nx = np.array([(-6*r+6*r**2)/h, 1-4*r+3*r**2,
                       (6*r-6*r**2)/h, -2*r+3*r**2])
        Nxx = np.array([(-6+12*r)/h**2, (-4+6*r)/h,
                        (6-12*r)/h**2, (-2+6*r)/h])
        mass += weight * mu * np.outer(N, N)
        stiffness += weight * (tension*np.outer(Nx, Nx) + rigidity*np.outer(Nxx, Nxx))
    size = 2 * (elements + 1)
    M = np.zeros((size, size))
    K = np.zeros_like(M)
    for e in range(elements):
        span = slice(2*e, 2*e + 4)
        M[span, span] += mass
        K[span, span] += stiffness
    free = np.ones(size, dtype=bool)
    free[[0, -2]] = False
    if support != 'pinned':
        free[1] = False
    if support == 'both_clamped':
        free[-1] = False
    select = np.ix_(free, free)
    eigenvalues = eigh(K[select], M[select], subset_by_index=(0, 4), eigvals_only=True)
    if np.min(eigenvalues) <= 0:
        raise ArithmeticError('nonpositive finite-element frequency')
    return np.sqrt(eigenvalues) / (2 * np.pi)


def main():
    parser = argparse.ArgumentParser(description='Estimate tension and flexural rigidity of a pinned uniform beam.')
    parser.add_argument('--length', type=float, required=True, help='free span, metres')
    parser.add_argument('--mu', type=float, required=True, help='linear density, kg/m')
    parser.add_argument('--modes', type=int, nargs='+', required=True)
    parser.add_argument('--hz', type=float, nargs='+', required=True)
    args = parser.parse_args()
    try:
        t, d, residual = fit(args.length, args.mu, args.modes, args.hz)
    except ValueError as exc:
        parser.error(str(exc))
    answer = dict(tension_N=t, rigidity_N_m2=d, nonphysical=bool(t <= 0 or d < 0),
                  max_relative_frequency_residual=residual,
                  residual_has_redundancy=len(args.modes) > 2)
    if 1 in args.modes:
        answer['string_tension_N'] = 4 * args.mu * args.length**2 * args.hz[args.modes.index(1)]**2
    print(json.dumps(answer, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
