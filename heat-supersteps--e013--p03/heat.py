"""Periodic heat equation, real-space integration, and analytic diagnostics."""
import math

import numpy as np


METHODS = [("Euler", 1, 0.0)] + [
    ("STS", s, nu) for s in (4, 8) for nu in (0.001, 0.02, 0.08)
]
REFINEMENTS = (1, 1.25, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32)
FIELDS = ("low", "high", "mixed")


def rates(n):
    return 4*n*n*np.sin(np.pi*np.arange(n//2+1)/n)**2


def initial(n):
    j = np.arange(n)
    lo = np.sin(2*np.pi*j/n)
    hi = np.where(j % 2 == 0, 1., -1.)
    return np.stack((lo, hi, lo + 0.3*hi))


def stages(n, s, nu):
    """Largest to smallest, exactly as indexed in the paper."""
    h = 0.5 / n**2
    if s == 1:
        return np.array([h])
    angles = np.pi*(np.arange(s)+0.5)/s
    return h / (1 + nu - (1 - nu)*np.cos(angles))


def exact(u, t):
    n = u.shape[-1]
    return np.fft.irfft(np.fft.rfft(u)*np.exp(-t*rates(n)), n=n)


def laplacian(u):
    """Three-point stencil with periodic wrap on the last axis."""
    result = -2*u
    result[..., 1:] += u[..., :-1]
    result[..., :-1] += u[..., 1:]
    result[..., 0] += u[..., -1]
    result[..., -1] += u[..., 0]
    return result*u.shape[-1]**2


def advance(u0, steps, cycles):
    u = u0.copy()
    peak_sq = np.sum(u*u, axis=-1)
    calls = 0
    for _ in range(cycles):
        for dt in steps:
            u += dt*laplacian(u)
            calls += 1
            peak_sq = np.maximum(peak_sq, np.sum(u*u, axis=-1))
    return u, calls, np.sqrt(peak_sq)/np.linalg.norm(u0, axis=-1)


def case(n, horizon, total):
    u0 = initial(n)
    norm = np.linalg.norm(u0, axis=-1)
    spectrum = np.fft.rfft(u0)
    target = exact(u0, total)
    lambdas = rates(n)
    records = []
    for method, s, nu in METHODS:
        base = stages(n, s, nu)[::-1]
        counts = {math.ceil(r*total/base.sum()) for r in REFINEMENTS}
        for cycles in sorted(counts):
            factor = total/(cycles*base.sum())
            steps = base*factor
            u, calls, real_peak = advance(u0, steps, cycles)
            poly = np.prod(1-steps[:, None]*lambdas, axis=0)
            prediction = np.fft.irfft(spectrum*poly**cycles, n=n)
            gap = np.linalg.norm(prediction-u, axis=-1)/norm
            error = np.linalg.norm(target-u, axis=-1)/norm
            for i, field in enumerate(FIELDS):
                records.append(dict(n=n, horizon=horizon, total=total, field=field, method=method,
                                    stages=s, damping=nu, cycles=cycles, scale=factor, calls=calls,
                                    error=error[i], field_peak=real_peak[i], modal_gap=gap[i],
                                    verified=bool(gap[i] <= 1e-8 and np.isfinite(error[i]))))
    return records


def compare(records, tolerances):
    """One result per input × tolerance, preserving both sides' missingness."""
    groups = {}
    for row in records:
        key = (row["n"], row["horizon"], row["total"], row["field"])
        groups.setdefault(key, []).append(row)
    results = []
    for (n, horizon, total, field), rows in groups.items():
        for tolerance in tolerances:
            accepted = [r for r in rows if r["verified"] and r["error"] <= tolerance]
            result = dict(n=n, horizon=horizon, total=total, field=field, tolerance=tolerance)
            for method in ("Euler", "STS"):
                candidates = [r for r in accepted if r["method"] == method]
                best = min(candidates, key=lambda r: (r["calls"], r["stages"], r["damping"]), default={})
                for name in ("calls", "error", "stages", "damping", "cycles"):
                    result[f"{method}_{name}"] = best.get(name)
            e, s = (result[k+"_calls"] for k in ("Euler", "STS"))
            result["ratio"] = e/s if e is not None and s is not None else None
            results.append(result)
    return results


def prefixes(n):
    output = []
    spectrum = rates(n)
    for method, s, nu in METHODS:
        for order in ("long_first", "short_first"):
            seq = stages(n, s, nu)
            if order == "short_first":
                seq = seq[::-1]
            gain = np.ones_like(spectrum)
            for j, dt in enumerate([0., *seq]):
                gain *= 1-dt*spectrum
                peak_mode = int(np.argmax(abs(gain)))
                output.append(dict(n=n, method=method, stages=s, damping=nu, order=order,
                                   stage=j, dt=dt, max_gain=abs(gain[peak_mode]), peak_mode=peak_mode,
                                   nonzero_max=max(abs(gain[1:])), nyquist=gain[-1]))
    return output
