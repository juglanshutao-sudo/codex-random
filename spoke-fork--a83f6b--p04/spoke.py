"""Uniform tensioned-beam forward models and pinned inverse. SI units throughout."""
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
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


def observations(length, mu, modes, hz):
    """Convert supplied decimal measurements into exact (n², transformed force) pairs."""
    length, mu = Fraction(str(length)), Fraction(str(mu))
    if length <= 0 or mu <= 0:
        raise ValueError('length and mass per unit length must be positive')
    if len(hz) != len(modes) or len(modes) < 2 or len(set(modes)) != len(modes):
        raise ValueError('supply at least two distinct mode/frequency pairs')
    points = []
    for mode, frequency in zip(modes, hz):
        if int(mode) != mode or mode < 1:
            raise ValueError('mode indices must be positive integers')
        frequency = Fraction(str(frequency))
        if frequency <= 0:
            raise ValueError('frequencies must be positive')
        points.append((int(mode)**2, 4 * mu * (length * frequency / int(mode))**2))
    return sorted(points)


def decimal_fit(points):
    """Least squares on rational inputs; only the final frequency residual is rounded."""
    count = len(points)
    sx = sum(x for x, _ in points)
    sy = sum(y for _, y in points)
    sxx = sum(x*x for x, _ in points)
    sxy = sum(x*y for x, y in points)
    slope = (count*sxy - sx*sy) / (count*sxx - sx*sx)
    tension = (sy - slope*sx) / count
    ratios = [(tension + slope*x) / y for x, y in points]
    # |sqrt(r)-1| = |r-1|/(sqrt(r)+1), retaining tiny nonzero residuals.
    residual = (max(float(abs(r-1)) / (math.sqrt(r)+1) for r in ratios)
                if min(ratios) >= 0 else None)
    return tension, slope, residual


def parameter_intervals(length, points, error):
    if not 0 <= error < 1:
        raise ValueError('relative frequency error bound must be in [0, 1)')
    bands = [(x, y/(1+error)**2, y/(1-error)**2) for x,y in points]
    # For T >= 0, the line's slope cannot exceed any upper bound divided by x.
    slope_low = Fraction(0)
    slope_high = min(high / x for x, _, high in bands)
    for i, (left_x, left_low, left_high) in enumerate(bands):
        for right_x, right_low, right_high in bands[i+1:]:
            width = right_x - left_x
            slope_low = max(slope_low, (right_low - left_high) / width)
            slope_high = min(slope_high, (right_high - left_low) / width)
    output = {'relative_hz_bound': float(error), 'relative_hz_bound_exact': str(error)}
    if slope_low > slope_high:
        return {**output, 'status': 'no_nonnegative_solution'}
    # At increasing slope both admissible intercept envelopes are nonincreasing.
    t_low = max(Fraction(0), max(low - slope_high*x for x, low, _ in bands))
    t_high = min(high - slope_low*x for x, _, high in bands)
    pi2_ei = [slope_low * length**2, slope_high * length**2]
    return {**output, 'status': 'feasible',
            'tension_N': [float(t_low), float(t_high)],
            'rigidity_N_m2': [float(v) / math.pi**2 for v in pi2_ei],
            'zero_rigidity_possible': slope_low == 0,
            'exact_bounds': {'tension_N': [str(t_low), str(t_high)],
                             'pi_squared_times_rigidity_N_m2': [str(v) for v in pi2_ei]}}


def bounded_parameters(length, mu, modes, hz, relative_bound):
    """Exact feasibility and marginal bounds for decimal input measurements.

    Pass strings/Decimals to retain instrument text. A floating input supplies
    only the digits in its decimal string representation.
    """
    points = observations(length, mu, modes, hz)
    return parameter_intervals(Fraction(str(length)), points, Fraction(str(relative_bound)))


def decimal_input(text):
    try:
        value = Decimal(text)
        if not value.is_finite():
            raise ValueError
        return Fraction(value)
    except (ValueError, InvalidOperation) as exc:
        raise argparse.ArgumentTypeError('expected a finite decimal number') from exc


def main():
    parser = argparse.ArgumentParser(description='Estimate tension and flexural rigidity of a pinned uniform beam.')
    parser.add_argument('--length', type=decimal_input, required=True, help='free span, metres')
    parser.add_argument('--mu', type=decimal_input, required=True, help='linear density, kg/m')
    parser.add_argument('--modes', type=int, nargs='+', required=True)
    parser.add_argument('--hz', type=decimal_input, nargs='+', required=True)
    parser.add_argument('--relative-hz-bound', type=decimal_input, metavar='FRACTION',
                        help='optional maximum relative error per frequency, e.g. 0.005')
    args = parser.parse_args()
    try:
        points = observations(args.length, args.mu, args.modes, args.hz)
        tension, slope, residual = decimal_fit(points)
        bad = [name for name, condition in [('tension_N', tension <= 0),
                                            ('rigidity_N_m2', slope < 0)] if condition]
        answer = dict(tension_N=float(tension), rigidity_N_m2=float(slope * args.length**2)/math.pi**2,
                      nonphysical=bool(bad), inadmissible_parameters=bad,
                      max_relative_frequency_residual=residual,
                      residual_has_redundancy=len(points) > 2)
        if args.relative_hz_bound is not None:
            answer['bounded_error_intervals'] = parameter_intervals(args.length, points, args.relative_hz_bound)
        if points[0][0] == 1:
            answer['string_tension_N'] = float(points[0][1])
        print(json.dumps(answer, indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
