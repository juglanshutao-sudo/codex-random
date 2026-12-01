"""Two-probe inverse estimators for a periodic heat-conduction experiment."""
import math

import numpy as np


METHODS = ("amplitude", "phase", "guided_phase", "sample_range")
TWO_PI = 2 * math.pi


def temperature(times, depth, diffusivity, period, amplitude, initial_phase):
    """Periodic half-space solution with zero mean; time and depth in SI."""
    damping_depth = math.sqrt(diffusivity * period / math.pi)
    depth_ratio = depth / damping_depth
    return (amplitude * math.exp(-depth_ratio)
            * np.cos(TWO_PI * times / period + initial_phase - depth_ratio))


def infer(times, temperatures, spacing, period):
    """Return method -> (diffusivity or None, status); rows correspond to probes."""
    t = np.asarray(times, dtype=float)
    y = np.asarray(temperatures, dtype=float)
    if (t.ndim != 1 or t.size < 2 or y.shape != (2, t.size)
            or not np.all(np.isfinite(t)) or not np.all(np.isfinite(y))
            or not (math.isfinite(spacing) and spacing > 0)
            or not (math.isfinite(period) and period > 0)):
        raise ValueError("expected finite paired probe readings, positive spacing and period")

    scale = math.pi * spacing**2 / period

    def estimate(damping):
        return ((scale / damping**2, "ok") if damping > 1e-12
                else (None, "nonpositive_or_unresolved"))

    def attenuation(amplitudes):
        if np.any(amplitudes <= amplitude_floors):
            return math.nan
        return math.log(amplitudes[0] / amplitudes[1])

    # Per-record precision floor in temperature units, not a noise model.
    amplitude_floors = 32 * np.finfo(float).eps * np.max(np.abs(y), axis=1)
    output = {"sample_range": estimate(attenuation(np.ptp(y, axis=1)))}
    angle = TWO_PI * t / period
    design = np.column_stack([np.ones(t.size), np.cos(angle), np.sin(angle)])
    centered = y - y[:, :1]
    coefficients, _, rank, singular = np.linalg.lstsq(design, centered.T, rcond=1e-12)
    if rank != 3:
        output.update({key: (None, "rank_deficient") for key in METHODS[:3]})
        return output

    phasors = coefficients[1] - 1j * coefficients[2]
    amp = np.abs(phasors)
    damping = attenuation(amp)
    output["amplitude"] = estimate(damping)
    if np.any(amp <= amplitude_floors):
        output.update({key: (None, "unresolved_amplitude") for key in METHODS[1:3]})
        return output

    lag = float((np.angle(phasors[0]) - np.angle(phasors[1])) % TWO_PI)
    # At a whole turn arg() has two floating representations of the same lag.
    # Raw-reading resolution limits each fitted phase inversely with amplitude.
    seam_width = max(1e-12, float(singular[0] / singular[-1] * np.sum(amplitude_floors / amp)))
    if min(lag, TWO_PI - lag) <= seam_width:
        lag = 0.0
        output["phase"] = (None, "unresolved_phase_seam")
    else:
        output["phase"] = estimate(lag)
    if not math.isfinite(damping) or damping <= 1e-12:
        output["guided_phase"] = (None, "unresolved_attenuation")
    else:
        branch = max(0, round((damping - lag) / TWO_PI))
        output["guided_phase"] = estimate(lag + TWO_PI * branch)
    return output
