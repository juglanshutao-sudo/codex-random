"""Two fixed-window estimators. Neither API takes a specimen label or frequency."""
from dataclasses import dataclass
import math

import numpy as np

FRAME = 1024
LOW_HZ = 60
HIGH_HZ = 1000
MIN_STRENGTH = 0.65
YIN_FIRST = 0.10
PRIMARY = ("yin", "acf")
METHODS = (*PRIMARY, "acf_early")
NEAR_PEAK = 0.02


@dataclass(frozen=True)
class Reading:
    hz: float | None
    lag: float | None
    strength: float | None
    decision: str


def curves(frame, maximum):
    """Fixed integration length at every lag, including the two interpolation guards."""
    x = np.asarray(frame, dtype=float)
    x = x - x.mean()
    width = len(x) - maximum
    energy = np.concatenate(([0.0], np.cumsum(x * x)))
    shifted_energy = energy[width:] - energy[:-width]
    cross = np.correlate(x, x[:width], mode="valid")
    base_energy = shifted_energy[0]
    difference = np.maximum(0.0, base_energy + shifted_energy - 2 * cross)
    sums = np.cumsum(difference[1:])
    cmnd = np.ones_like(difference)
    np.divide(difference[1:] * np.arange(1, maximum + 1), sums,
              out=cmnd[1:], where=sums > 0)
    denominator = np.sqrt(base_energy * shifted_energy)
    rho = np.divide(cross, denominator, out=np.zeros_like(cross), where=denominator > 0)
    return cmnd, np.clip(rho, -1, 1)


def turn(curve, k):
    """Three-sample vertex around a local extremum."""
    left, center, right = curve[k-1:k+2]
    curvature = left + right - 2 * center
    delta = 0.5 * (left - right) / curvature if curvature else 0.0
    return k + float(np.clip(delta, -0.5, 0.5))


def candidates(curve, rate):
    """Local minima only; fit both a fractional lag and an admissible frequency."""
    possible = np.flatnonzero((curve[1:-1] < curve[:-2]) &
                              (curve[1:-1] <= curve[2:])) + 1
    result = []
    for k in possible:
        if math.floor(rate / HIGH_HZ) <= k <= math.ceil(rate / LOW_HZ):
            lag = turn(curve, k)
            shortest = rate / HIGH_HZ
            longest = rate / LOW_HZ
            # Keep a boundary extremum whose sub-sample vertex overshoots by
            # at most the integer lag grid's half-sample resolution.
            if shortest - 0.5 <= lag <= longest + 0.5:
                result.append((int(k), min(longest, max(shortest, lag))))
    return result


def read_candidate(candidate, score, rate, decision):
    if candidate is None:
        return Reading(None, None, None, "no_extremum")
    k, lag = candidate
    strength = float(score[k])
    accepted = strength >= MIN_STRENGTH
    hz = min(HIGH_HZ, max(LOW_HZ, rate / lag)) if accepted else None
    return Reading(hz, lag, strength,
                   decision if accepted else "weak_periodicity")


def estimate(frame, rate):
    if rate != 16000 or len(frame) != FRAME:
        raise ValueError("expected exactly 1024 samples at 16000 Hz")
    x = np.asarray(frame, dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("expected finite mono samples")
    if np.std(x) < 0.0001:
        return {m: Reading(None, None, None, "below_rms_floor") for m in METHODS}
    cmnd, rho = curves(x, math.ceil(rate / LOW_HZ) + 1)
    troughs = candidates(cmnd, rate)
    peaks = candidates(-rho, rate)
    first = next((p for p in troughs if cmnd[p[0]] < YIN_FIRST), None)
    best_yin = first or min(troughs, key=lambda p: cmnd[p[0]], default=None)
    best_acf = max(peaks, key=lambda p: rho[p[0]], default=None)
    early_acf = None
    if best_acf:
        floor = rho[best_acf[0]] - NEAR_PEAK
        early_acf = next(p for p in peaks if rho[p[0]] >= floor)
    return {
        "yin": read_candidate(best_yin, 1 - cmnd, rate, "first_trough" if first else "deepest_trough"),
        "acf": read_candidate(best_acf, rho, rate, "strongest_peak"),
        "acf_early": read_candidate(early_acf, rho, rate, "earliest_near_peak"),
    }
