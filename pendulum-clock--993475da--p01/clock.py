"""Fixed-work solvers for q'' = -sin(q), in units with g/L = 1."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import brentq
from scipy.special import ellipkm1

METHODS = ("euler", "verlet", "rk4")


def period(amplitude):
    """Exact libration period, using the complementary parameter near the saddle."""
    if not 0 < amplitude < math.pi or 2 * math.sin(amplitude / 2) ** 2 == 0:
        raise ValueError("amplitude must be in (0, pi) with representable energy")
    return float(4 * ellipkm1(math.cos(amplitude / 2) ** 2))


@dataclass
class Trajectory:
    t: np.ndarray
    q: np.ndarray
    p: np.ndarray
    calls: int


def integrate(method, amplitude, periods, calls_per_period, release="turning"):
    reference = period(amplitude)
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")
    if not isinstance(periods, int) or periods < 1:
        raise ValueError("periods must be a positive integer")
    if not isinstance(calls_per_period, int) or calls_per_period < 4 or calls_per_period % 4:
        raise ValueError("calls per period must be a positive multiple of four")

    if release == "turning":
        angle, momentum = amplitude, 0.0
    elif release == "bottom":
        angle, momentum = 0.0, 2 * math.sin(amplitude / 2)
        if momentum == 2:
            raise ValueError("bottom release rounds onto the separatrix at this amplitude")
    else:
        raise ValueError(f"unknown release phase {release!r}")

    budget = periods * calls_per_period
    steps = {"euler": budget, "verlet": budget - 1, "rk4": budget // 4}[method]
    times = np.linspace(0.0, periods * reference, steps + 1)
    step = times[-1].item() / steps
    angles = np.empty(steps + 1)
    momenta = np.empty(steps + 1)
    angles[0], momenta[0] = angle, momentum
    count = 0

    def force(position):
        nonlocal count
        count += 1
        return -math.sin(position)

    if method == "verlet":
        acceleration = force(angle)
    for i in range(1, steps + 1):
        if method == "euler":        # Symplectic Euler, kick then drift
            momentum += step * force(angle)
            angle += step * momentum
        elif method == "verlet":     # Carry the previous endpoint acceleration
            momentum += 0.5 * step * acceleration
            angle += step * momentum
            acceleration = force(angle)
            momentum += 0.5 * step * acceleration
        else:                       # Classical RK4 on (q,p)
            a1 = force(angle)
            v2 = momentum + 0.5 * step * a1
            a2 = force(angle + 0.5 * step * momentum)
            v3 = momentum + 0.5 * step * a2
            a3 = force(angle + 0.5 * step * v2)
            v4 = momentum + step * a3
            a4 = force(angle + step * v3)
            angle += step * (momentum + 2*v2 + 2*v3 + v4) / 6
            momentum += step * (a1 + 2*a2 + 2*a3 + a4) / 6
        angles[i], momenta[i] = angle, momentum

    if count != budget:
        raise RuntimeError(f"force accounting error: used {count}, allocated {budget}")
    return Trajectory(times, angles, momenta, count)


def energy(q, p):
    return 0.5 * p**2 + 2 * np.sin(q/2)**2


def crossings(tr):
    """Descending q=0 events. Cubic Hermite uses recorded endpoint velocities."""
    indices = np.flatnonzero((tr.q[:-1] > 0) & (tr.q[1:] <= 0))
    times = []
    for i in indices:
        h = tr.t[i+1] - tr.t[i]
        q0, q1 = tr.q[i:i+2]
        p0, p1 = tr.p[i:i+2]

        def position(s):
            return ((1 + 2*s)*(1-s)**2*q0 + s*(1-s)**2*h*p0
                    + s*s*(3-2*s)*q1 + s*s*(s-1)*h*p1)

        fraction = brentq(position, 0, 1, xtol=1e-15)
        times.append(float(tr.t[i] + h * fraction))
    return np.asarray(times)


def window_mean(t, values, left, right):
    """Average a piecewise-linear time history over the closed interval."""
    interior = (left < t) & (t < right)
    grid = np.r_[left, t[interior], right]
    data = np.r_[np.interp(left, t, values), values[interior], np.interp(right, t, values)]
    return float(np.trapezoid(data, grid) / (right - left))


def diagnose(tr, amplitude, periods):
    ref = period(amplitude)
    initial_energy = energy(tr.q[0], tr.p[0])
    if initial_energy < np.finfo(float).tiny:
        # Normalize the two terms before squaring at subnormal energy.
        # hypot also supports releasing the same orbit from a moving phase.
        scale = math.hypot(tr.p[0], 2 * math.sin(tr.q[0] / 2))
        error = (tr.p / scale)**2 + (2 * np.sin(tr.q / 2) / scale)**2 - 1
    else:
        error = energy(tr.q, tr.p) / initial_energy - 1
    window = min(5, periods / 2) * ref
    early = window_mean(tr.t, error, 0.0, window)
    late = window_mean(tr.t, error, tr.t[-1] - window, tr.t[-1])
    events = crossings(tr)
    first_periods = np.diff(events[:6])
    return {
        "force_calls": tr.calls,
        "steps": len(tr.t) - 1,
        "step_size": tr.t[-1] / (len(tr.t) - 1),
        "exact_period": ref,
        "max_rel_energy_error": float(np.max(np.abs(error))),
        "early_mean_rel_energy": early,
        "late_mean_rel_energy": late,
        "energy_drift": late - early,
        "first5_rel_period_bias": float(np.median(first_periods) / ref - 1)
        if len(first_periods) == 5 else None,
        "descending_crossings": len(events),
        "crossed_barrier": bool(np.any(np.abs(tr.q) >= math.pi)),
    }, events
