"""Real FIR zero reflection, plus reconstruction from a sampled amplitude alone."""
import numpy as np


def factor(group, flipped=False):
    """Groups are signed real roots [a], or conjugate pairs [radius, turns]."""
    if len(group) == 1:
        root, = group
        if not np.isfinite(root) or not 0 < abs(root) < 1:
            raise ValueError("a real root must satisfy 0 < abs(root) < 1")
        if flipped:
            return np.array([abs(root), -np.sign(root)])
        return np.array([1., -root])
    if len(group) != 2:
        raise ValueError("supply [root] or [radius, angle_in_turns]")
    radius, turns = group
    if not 0 < radius < 1 or not 0 < turns < .5:
        raise ValueError("pairs require 0 < radius < 1 and 0 < angle < 0.5 turns")
    taps = np.array([1., -2 * radius * np.cos(2 * np.pi * turns), radius ** 2])
    return taps[::-1] if flipped else taps


def impulse(groups, mask=0):
    h = np.array([1.])
    for i, group in enumerate(groups):
        h = np.convolve(h, factor(group, bool(mask & (1 << i))))
    return h


def direct_magnitude(h, turns):
    """Horner evaluation of h[0] + h[1]z^-1 + ... on arbitrary frequencies."""
    return np.abs(np.polynomial.polynomial.polyval(np.exp(-2j * np.pi * turns), h))


def factor_magnitude(groups, turns):
    """Stable root distances. Reflection with the correct gain preserves each distance."""
    turns = np.asarray(turns)
    result = np.ones_like(turns, dtype=float)
    for group in groups:
        radius = abs(group[0])
        angles = ([0. if group[0] > 0 else .5] if len(group) == 1
                  else [group[1], -group[1]])
        for angle in angles:
            # hypot(1-r, 2 sqrt(r) sin(pi delta)) avoids polynomial cancellation.
            delta = turns-angle
            delta = delta - np.rint(delta)
            result *= np.hypot(1-radius, 2*np.sqrt(radius)*np.sin(np.pi*delta))
    return result


def root_metrics(taps):
    roots = np.roots(taps)
    radius = float(np.max(np.abs(roots), initial=0.))
    status = ("outside" if radius > 1+1e-10 else
              "inside" if radius < 1-1e-10 else "near-boundary")
    return {"max_root_radius": radius, "root_status": status}


def amplitudes(magnitude):
    """Validate a full grid of real-FIR amplitude samples."""
    mag = np.asarray(magnitude, dtype=float)
    if mag.ndim != 1 or len(mag) < 3 or not np.all(np.isfinite(mag)) or np.any(mag < 0):
        raise ValueError("supply a nonnegative finite full-grid amplitude vector")
    if not np.allclose(mag[1:], mag[:0:-1], rtol=1e-10, atol=1e-13 * max(mag)):
        raise ValueError("full-grid amplitudes must have real-FIR even symmetry")
    if max(mag) == 0:
        raise ValueError("spectrum must have a positive peak")
    return mag


def reconstruct(magnitude, floor=0.):
    """Full periodic, positive-leading homomorphic estimate. Input is N amplitudes."""
    mag = amplitudes(magnitude)
    if not 0 <= floor <= 1:
        raise ValueError("floor must be in [0,1], spectrum must have positive peak")
    clipped = np.maximum(mag, max(mag) * floor)
    if np.any(clipped == 0):
        raise ValueError("a sampled zero has undefined log amplitude; set a positive floor")
    cep = np.fft.ifft(np.log(clipped)).real
    n = len(mag)
    causal = np.zeros_like(cep)
    causal[0] = cep[0]
    causal[1:(n + 1) // 2] = 2 * cep[1:(n + 1) // 2]
    if n % 2 == 0:
        causal[n // 2] = cep[n // 2]
    return np.fft.ifft(np.exp(np.fft.fft(causal))).real


def relative_error(estimate, truth):
    return float(np.linalg.norm(estimate - truth) / np.linalg.norm(truth))
