"""Finite-volume shallow water on a 10 m closed interval. SI units."""
from dataclasses import dataclass
import math

import numpy as np

G = 9.81
LENGTH = 10.
SCHEMES = ("centered", "hydrostatic", "reference")
DEFAULT = dict(bed="step", height=.8, level=1., amplitude=.001, cells=64, time=.55)


def validate(case):
    if not isinstance(case, dict) or set(case) != set(DEFAULT):
        raise ValueError("case needs exactly bed, height, level, amplitude, cells, time")
    if case["bed"] not in ("flat", "step", "hill"):
        raise ValueError("bed must be flat, step or hill")
    if type(case["cells"]) != int or not 8 <= case["cells"] <= 4096:
        raise ValueError("cells must be an integer from 8 to 4096")
    for key, low, high in [("time", 0, 2), ("height", 0, 3), ("level", .05, 3), ("amplitude", 0, 1)]:
        v = case[key]
        if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
            raise ValueError(f"{key} must be a finite number in [{low}, {high}]")
    if case["bed"] == "flat" and case["height"] != 0:
        raise ValueError("flat bed requires height 0")


def coordinates(cells):
    return (np.arange(cells) + .5) * (LENGTH / cells)


def step_index(n):
    """Place a discontinuity on a face; exact midpoint ties use the upstream face."""
    return n // 2


def initial(case, *, step_face=None):
    validate(case)
    x = coordinates(case["cells"])
    shape = np.zeros_like(x)
    if case["bed"] == "step":
        face = step_index(len(x)) if step_face is None else step_face
        shape = (np.arange(len(x)) >= face).astype(float)
    elif case["bed"] == "hill":
        shape = np.cos(.5 * np.pi * np.clip((x - 5.5) / 1.75, -1, 1)) ** 2
    bed = case["height"] * shape
    # Compact pulse. Mask the support explicitly to avoid a tail over a dry bank.
    inside = np.abs(x - 3.5) < .85
    pulse = np.zeros_like(x)
    pulse[inside] = np.cos(.5 * np.pi * (x[inside] - 3.5) / .85) ** 2
    depth = np.maximum(case["level"] + case["amplitude"] * pulse - bed, 0.)
    return bed, depth, np.zeros_like(x)


def velocity(h, q):
    # A subnormal tail falls below meaningful float64 depth but may retain momentum.
    # Use exact wet-cell division; any numerical failure is explicit in evolve().
    return np.divide(q, h, out=np.zeros_like(q), where=h > 0)


def physical_flux(h, u):
    return h * u, h * u ** 2 + (G / 2) * h ** 2


def rates(bed, h, q, method):
    """Signed face contributions to each cell, not yet divided by dx."""
    z = np.pad(bed, 1, mode="edge")
    hh = np.pad(h, 1, mode="edge")
    qq = np.r_[-q[0], q, -q[-1]]
    u = velocity(hh, qq)
    ul, ur = u[:-1], u[1:]
    hl, hr = hh[:-1], hh[1:]
    if method != "centered":
        sill = np.maximum(z[:-1], z[1:])
        # Subtract the bed jump first, retaining tiny wet depths on equal beds.
        hl = np.maximum(0., hl - (sill - z[:-1]))
        hr = np.maximum(0., hr - (sill - z[1:]))
    ql, pl = physical_flux(hl, ul)
    qr, pr = physical_flux(hr, ur)
    cl, cr = np.sqrt(G * hl), np.sqrt(G * hr)
    if method == "reference":
        left = np.minimum(np.minimum(ul - cl, ur - cr), 0.)
        right = np.maximum(np.maximum(ul + cl, ur + cr), 0.)
        # One-sided dry Riemann fans extend twice the wet gravity wave speed.
        left = np.where((hl == 0) & (hr > 0), np.minimum(0., ur - 2 * cr), left)
        right = np.where((hr == 0) & (hl > 0), np.maximum(0., ul + 2 * cl), right)
        span = right - left
        divisor = np.where(span > 0, span, 1.)
        fh = (right * ql - left * qr + left * right * (hr - hl)) / divisor
        fq = (right * pl - left * pr + left * right * (qr - ql)) / divisor
        max_speed = np.max(np.maximum(-left, right))
    else:
        speed = np.maximum(np.abs(ul) + cl, np.abs(ur) + cr)
        fh = .5 * (ql + qr - speed * (hr - hl))
        fq = .5 * (pl + pr - speed * (qr - ql))
        max_speed = np.max(speed)
    dh = -np.diff(fh)
    if method == "centered":
        dq = -np.diff(fq) - .5 * G * h * (z[2:] - z[:-2])
    else:
        left_pressure = fq + .5 * G * (hh[:-1] ** 2 - hl ** 2)
        right_pressure = fq + .5 * G * (hh[1:] ** 2 - hr ** 2)
        dq = right_pressure[:-1] - left_pressure[1:]
    return dh, dq, max_speed


@dataclass
class Result:
    h: np.ndarray
    q: np.ndarray
    steps: int
    min_h: float
    max_flow: float
    mass_drift: float
    snapshots: list


def evolve(bed, h, q, end, method, frames=1):
    if method not in SCHEMES:
        raise ValueError("unknown scheme")
    dx = LENGTH / len(h)
    t, steps = 0., 0
    initial_mass = dx * np.sum(h)
    min_h, max_flow, mass_drift = np.min(h), np.max(np.abs(q)), 0.
    snapshots = [(0., h.copy(), q.copy())]
    with np.errstate(divide="raise", invalid="raise", over="raise"):
        for target in np.linspace(0, end, frames + 1)[1:]:
            while t < target:
                dh, dq, max_speed = rates(bed, h, q, method)
                dt = min(target - t, .4 * dx / max_speed) if max_speed > 0 else target - t
                if t + dt == t or steps >= 120_000:
                    raise ValueError("time advance stalled")
                h = h + (dt / dx) * dh
                q = q + (dt / dx) * dq
                if np.any(h < 0) or not np.all(np.isfinite(h)) or not np.all(np.isfinite(q)):
                    raise ValueError("invalid state: depth/momentum positivity or finiteness")
                t += dt
                steps += 1
                min_h = min(min_h, np.min(h))
                max_flow = max(max_flow, np.max(np.abs(q)))
                mass_drift = max(mass_drift, abs(dx * np.sum(h) - initial_mass))
            snapshots.append((target, h.copy(), q.copy()))
    return Result(h, q, steps, min_h, max_flow, mass_drift, snapshots)
