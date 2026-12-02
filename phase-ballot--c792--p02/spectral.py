"""Whole-frame, single-peak frequency measurements for real-valued records."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Measurement:
    integer_bin: int
    quadratic_bin: float
    integer_hz: float
    quadratic_hz: float
    coherent_gain: float
    bin_amplitude: float
    fit_status: str


def estimate(samples, sample_rate, window="hann"):
    if not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("sample rate must be finite and positive")
    raw = np.asarray(samples)
    if raw.ndim != 1 or raw.size < 8 or np.iscomplexobj(raw):
        raise ValueError("supply one real channel with at least eight samples")
    signal = raw.astype(np.float64)
    if not np.isfinite(signal).all():
        raise ValueError("all samples must be finite")

    count = len(signal)
    if window == "hann":
        weights = np.sin(np.arange(count) * (np.pi / count)) ** 2
    elif window == "rectangular":
        weights = np.ones(count)
    else:
        raise ValueError("window must be hann or rectangular")

    # Scaling before multiplication and FFT preserves very quiet/loud frames.
    scale = float(np.max(np.abs(signal)))
    if scale == 0:
        raise ValueError("no spectral peak in a silent frame")
    magnitude = np.abs(np.fft.rfft(signal / scale * weights))
    peak = int(np.argmax(magnitude))
    center = float(magnitude[peak])
    if center == 0:
        raise ValueError("window removed all signal energy")
    edge = peak == 0 or peak == len(magnitude) - 1
    delta = 0.0
    status = "edge"
    if not edge:
        # Log ratios keep the vertex invariant under scaling. Below this
        # threshold, roundoff in a nominally zero neighbor drives the fit.
        sides = magnitude[[peak - 1, peak + 1]] / center
        if min(sides) <= 32 * np.finfo(float).eps:
            status = "neighbor_floor"
        else:
            left, right = np.log(sides)
            curvature = left + right
            if curvature >= -32 * np.finfo(float).eps:
                status = "flat"
            else:
                delta = float(0.5 * (left - right) / curvature)
                status = "fitted"

    # The last odd-length rFFT bin has a negative-frequency partner.
    factor = 1 if peak == 0 or (count % 2 == 0 and peak == count // 2) else 2
    amplitude = float(factor * center / weights.sum()) * scale
    if not np.isfinite(amplitude):
        raise ValueError("peak amplitude exceeds the supported numeric range")
    return Measurement(peak, peak + delta, (peak / count) * sample_rate,
                       ((peak + delta) / count) * sample_rate,
                       float(weights.mean()), amplitude, status)
