"""Fixed-end, spatial P1 string model. Length in m, wave speed in m/s."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.linalg import eigh


def validate_nodes(nodes):
    x = np.asarray(nodes, dtype=float)
    if x.ndim != 1 or not 3 <= len(x) <= 513:
        raise ValueError("provide 3 to 513 nodes (2 to 512 elements)")
    if not np.isfinite(x).all() or x[0] != 0 or np.any(np.diff(x) <= 0):
        raise ValueError("nodes in metres must start at zero and increase strictly")
    return x


def make_mesh(elements, length=1.0, epsilon=0.0):
    if not isinstance(elements, int) or not 2 <= elements <= 512:
        raise ValueError("elements must be an integer in [2, 512]")
    if not math.isfinite(length) or length <= 0:
        raise ValueError("length must be finite and positive")
    if not math.isfinite(epsilon) or abs(epsilon) >= 1:
        raise ValueError("alternation requires |epsilon| < 1")
    if epsilon and elements % 2:
        raise ValueError("an alternating mesh requires an even number of elements")
    x = np.linspace(0.0, length, elements + 1)
    x[1:-1:2] += epsilon * (length / elements)
    return validate_nodes(x)


def resolution_indicator(nodes):
    """eps times a dimensionless upper bound on the unit-speed spectral condition."""
    h = np.diff(validate_nodes(nodes)) / nodes[-1]
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        inv = 1. / h
        return 3. * np.finfo(float).eps * np.max(inv[:-1] + inv[1:]) / np.min(h[:-1] + h[1:])


RESOLUTION_LIMIT = 1e-7


def check_resolution(nodes):
    indicator = resolution_indicator(nodes)
    if not np.isfinite(indicator) or indicator > RESOLUTION_LIMIT:
        raise ValueError(f"mesh unresolved in float64: conditioning indicator {indicator:.3g} "
                         f"exceeds {RESOLUTION_LIMIT:g}; coarsen tiny spans or use higher precision")
    return indicator


def assemble(nodes):
    x = validate_nodes(nodes)
    check_resolution(x)
    n = len(x)
    stiffness = np.zeros((n, n))
    consistent = np.zeros_like(stiffness)
    lumped = np.zeros(n)
    # Assemble on a unit-length domain before converting the exported pencil to metres.
    length = x[-1]
    for i, h in enumerate(np.diff(x / length)):
        a = slice(i, i + 2)
        stiffness[a, a] += np.array([[1., -1.], [-1., 1.]]) / h
        local_mass = h * np.array([[2., 1.], [1., 2.]]) / 6.
        consistent[a, a] += local_mass
        lumped[a] += local_mass.sum(axis=1)
    internal = slice(1, -1)
    unit_matrices = stiffness[internal, internal], consistent[internal, internal], np.diag(lumped[internal])
    with np.errstate(over="ignore", under="ignore"):
        physical = unit_matrices[0] / length, unit_matrices[1] * length, unit_matrices[2] * length
    for unit, matrix in zip(unit_matrices, physical):
        if not np.isfinite(matrix).all() or np.any((unit != 0) & (abs(matrix) < np.finfo(float).tiny)):
            raise ValueError("physical matrix outside normal float64 range; rescale length units")
    return physical


def symbol_ratio(theta, weight):
    """Uniform P1 frequency / continuum frequency, including its limit at zero."""
    angle = np.asarray(theta) / 2
    return np.sinc(angle / np.pi) / np.sqrt(1 - 2 * weight * np.sin(angle)**2 / 3)


@dataclass
class Spectrum:
    mode: np.ndarray
    exact: np.ndarray
    fe: np.ndarray
    error: np.ndarray
    residual: np.ndarray


def solve(nodes, speed, weight, matrices=None, modes=None):
    x = validate_nodes(nodes)
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("wave speed must be finite and positive")
    if not math.isfinite(weight) or not 0 <= weight <= 1:
        raise ValueError("consistent mass weight must be in [0, 1]")
    length = x[-1]
    if matrices is None:
        K, M, D = assemble(x / length)
    else:
        check_resolution(x)
        physical_k, physical_m, physical_d = matrices
        K, M, D = physical_k * length, physical_m / length, physical_d / length
    B = (1 - weight) * D + weight * M
    # The normalized pencil has no 1/L² eigenvalues to underflow or overflow.
    eigenvalues, vectors = eigh(K, B)
    if np.any(eigenvalues <= 0):
        raise ValueError("computed nonpositive eigenvalue; check mesh conditioning")
    if modes is None:
        mode = np.arange(1, len(x) - 1)
    else:
        mode = np.asarray(modes)
        if mode.ndim != 1 or mode.dtype.kind not in "iu" or not len(mode) or np.any(mode < 1) or np.any(mode > len(eigenvalues)):
            raise ValueError("mode outside the internal spectrum")
        eigenvalues = eigenvalues[mode - 1]
        vectors = vectors[:, mode - 1]
    angular_unit = np.sqrt(eigenvalues)
    # Form the continuum fundamental without overflowing c/L before division by two.
    c_fraction, c_exponent = math.frexp(speed)
    l_fraction, l_exponent = math.frexp(length)
    fraction, exponent = c_fraction / l_fraction, c_exponent - l_exponent - 1
    with np.errstate(over="ignore", under="ignore"):
        fe = np.ldexp((fraction / np.pi) * angular_unit, exponent)
        exact = np.ldexp(fraction * mode, exponent)
    if not (np.isfinite(fe).all() and np.isfinite(exact).all() and np.all(fe >= np.finfo(float).tiny) and np.all(exact >= np.finfo(float).tiny)):
        raise ValueError("frequency outside floating point range; rescale physical units")
    error = angular_unit * (1. / np.pi) / mode - 1
    defect = K @ vectors - (B @ vectors) * eigenvalues
    norm = np.linalg.norm
    scale = (norm(K, np.inf) + eigenvalues * norm(B, np.inf)) * np.max(np.abs(vectors), axis=0)
    return Spectrum(mode, exact, fe, error, np.max(np.abs(defect), axis=0) / scale)
