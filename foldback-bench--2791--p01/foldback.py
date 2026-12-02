"""Offline, mono sample-rate converters and coherent sine measurements."""
from functools import lru_cache
from math import atan2, ceil, cos, gcd, isfinite, pi, sin

import numpy as np


METHODS = ("linear", "short", "long")


class Converter:
    """Rational grid, zero extension, and DC-normalized Hann-sinc phases."""
    def __init__(self, source, target, method):
        if not (isinstance(source, int) and isinstance(target, int)
                and 1000 <= target < source <= 192000):
            raise ValueError("rates must be integer Hz, 1000 <= target < source <= 192000")
        factor = gcd(source, target)
        self.up, self.down = target // factor, source // factor
        if source / target > 16 or self.up > 2048:
            raise ValueError("supported ratio is >= 1/16 with <= 2048 rational phases")
        if method not in METHODS:
            raise ValueError(f"unknown method {method!r}")
        phases = np.arange(self.up)[:, None] / self.up
        if method == "linear":
            self.offsets = np.array([0, 1])
            self.weights = np.column_stack((1-phases[:,0], phases[:,0]))
        else:
            width = {"short": 8, "long": 32}[method]
            radius = ceil(width * source / target)
            self.offsets = np.arange(-radius, radius+1)
            dist = phases - self.offsets
            taper = np.where(abs(dist) < radius, .5+.5*np.cos(np.pi*dist/radius), 0.)
            bandwidth = .91 * target/source
            weights = bandwidth * np.sinc(bandwidth*dist) * taper
            self.weights = weights / weights.sum(axis=1, keepdims=True)

    def __call__(self, x, *, start=0, frames=None):
        samples = np.asarray(x, dtype=float)
        if samples.ndim != 1 or not np.isfinite(samples).all():
            raise ValueError("expected a finite mono waveform")
        if not isinstance(start, int) or not 0 <= start <= len(samples):
            raise ValueError("invalid input start index")
        available = ((len(samples)-start)*self.up+self.down-1)//self.down
        frames = available if frames is None else frames
        if not isinstance(frames, int) or not 0 <= frames <= available:
            raise ValueError("requested output lies outside input duration")
        left = int(-self.offsets[0])
        padded = np.pad(samples, (left, int(self.offsets[-1])))
        out = np.empty(frames)
        for begin in range(0, frames, 512):
            ticks = np.arange(begin, min(begin+512, frames)) * self.down
            idx, phase = np.divmod(ticks, self.up)
            lookup = (idx+start+left)[:,None] + self.offsets
            out[begin:begin+len(idx)] = np.einsum("ij,ij->i", padded[lookup], self.weights[phase])
        return out


@lru_cache(maxsize=12)
def converter(source, target, method):
    return Converter(source, target, method)


def folded_hz(hz, target):
    return abs((hz+target/2) % target-target/2)


def amplitude_db(relative):
    return float(20*np.log10(max(float(relative), 1e-15)))


def measure(y, rate, hz, peak):
    """Fit a sinusoid at the predicted output frequency; retain all residuals in RMS."""
    angle = (2*np.pi*hz/rate) * np.arange(len(y))
    basis = np.column_stack((np.sin(angle), np.cos(angle)))
    coefficients = np.linalg.lstsq(basis, y, rcond=None)[0]
    measured_peak = np.linalg.norm(coefficients)
    total_rms = np.sqrt(np.mean(np.square(y)))
    return amplitude_db(measured_peak/peak), amplitude_db(total_rms/(peak/np.sqrt(2)))


def tone_probe(source, target, hz, phase, method):
    kernel = converter(source, target, method)
    if not (isfinite(hz) and 0 < hz < source/2 and isfinite(phase)):
        raise ValueError("expected a finite phase and frequency strictly inside source Nyquist")
    output_hz = folded_hz(hz, target)
    if output_hz == 0 or output_hz == target/2:
        raise ValueError("DC and Nyquist folds have phase-degenerate amplitude")
    guard = int(max(abs(kernel.offsets))) + 2
    frames = target//5
    final_input = ((frames-1)*source)//target
    times = np.arange(-guard, final_input+1+guard)
    peak = .5
    # libm range-reduces huge arguments before adding the much smaller sample phase.
    initial = phase if abs(phase) <= pi else atan2(sin(phase), cos(phase))
    x = peak*np.sin(2*np.pi*hz*times/source + initial)
    y = kernel(x, start=guard, frames=frames)
    tone_db, total_db = measure(y, target, output_hz, peak)
    return dict(source_hz=source, target_hz=target, input_hz=hz, output_hz=output_hz,
                phase_rad=phase, method=method, tone_db=tone_db, total_db=total_db)
