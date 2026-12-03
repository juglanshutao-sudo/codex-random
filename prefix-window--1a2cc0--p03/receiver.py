"""Offline complex-baseband OFDM receiver with exact channel knowledge."""
from dataclasses import dataclass
import json

import numpy as np

CHANNELS = {
    "flat": ((0, 1),),
    "delay": ((4, 1),),
    "weak": ((0, 1), (4, 0.2)),
    "strong": ((0, 1), (4, 0.75)),
    "deep": ((0, 1), (4, 0.99)),
    "null": ((0, 1), (4, 1)),
}
HOLDOUT = ((1, 0.8+0.1j), (3, 0.2-0.25j), (6, 0.12))
MASK = 1e-9


def qpsk(n, seed):
    if not 0 <= seed < 2**64:
        raise ValueError("seed must be in [0, 2^64)")
    rng = np.random.Generator(np.random.PCG64(seed))
    signs = 2*rng.integers(0, 2, size=(3, n, 2)) - 1
    return (signs[:, :, 0] + 1j*signs[:, :, 1]) / np.sqrt(2)


def taps_json(taps):
    return json.dumps([[d, complex(g).real, complex(g).imag] for d, g in taps],
                      separators=(",", ":"))


def evm(estimate, target):
    energy = np.linalg.norm(target)
    return float(np.linalg.norm(estimate-target) / energy) if energy else None


@dataclass
class Observation:
    metrics: dict
    observed: np.ndarray
    ideal: np.ndarray
    timing_equalized: np.ndarray
    bin_errors: list


class Transmission:
    def __init__(self, symbols, cp, taps):
        if symbols.ndim != 2 or symbols.shape[0] != 3:
            raise ValueError("expected three frequency-domain OFDM symbols")
        self.n = symbols.shape[1]
        if not 2 <= self.n <= 1024 or not 0 <= cp <= self.n:
            raise ValueError("use 2 ≤ N ≤ 1024 and 0 ≤ CP ≤ N")
        if not np.all(np.isfinite(symbols)):
            raise ValueError("symbols must be finite")
        delays = [d for d, _ in taps]
        if not delays or any(type(d) is not int or not 0 <= d < self.n for d in delays):
            raise ValueError("each channel delay must be an integer in [0, N)")
        if len(delays) != len(set(delays)):
            raise ValueError("combine gains at duplicate delays before use")
        if not all(1e-100 <= abs(gain) <= 1e100 for _,gain in taps):
            raise ValueError("use finite nonzero tap magnitudes from 1e-100 to 1e100")
        channel = np.zeros(max(delays)+1, dtype=complex)
        for delay, gain in taps:
            channel[delay] = gain
        self.cp, self.taps = cp, taps
        self.safe = (max(delays)-cp, min(delays))
        body = np.fft.ifft(symbols, axis=1)
        block = np.concatenate([body[:, self.n-cp:], body], axis=1)
        stream = block.ravel()
        self.linear = np.convolve(stream, channel, mode="full")
        self.nominal = self.n + 2*cp
        # Every contributing input must lie inside the three transmitted blocks.
        self.available = (max(delays)-self.nominal,
                          len(stream)-self.n+min(delays)-self.nominal)
        self.target = symbols[1]
        self.h = np.fft.fft(channel, n=self.n)
        self.active = np.abs(self.h) > MASK*np.max(np.abs(self.h))
        self.bins = np.arange(self.n)

    def conditioning(self):
        """Numerical diagnostics on the actual equalization set."""
        gain = np.abs(self.h)
        retained = gain[self.active]
        floor = float(retained.min())
        peak = float(gain.max())
        def indices(mask):
            return ",".join(map(str, self.bins[mask]))
        return {
            "mask_relative": MASK, "mask_abs_threshold": MASK*peak,
            "h_max_abs": peak, "h_min_abs": float(gain.min()),
            "h_min_retained_abs": floor, "retained_condition": peak/floor,
            "max_retained_zf_gain": 1/floor,
            "computed_zero_bins": indices(gain == 0),
            "masked_nonzero_bins": indices((gain > 0) & ~self.active),
        }

    def observe(self, offset, cfo):
        if not self.available[0] <= offset <= self.available[1]:
            raise ValueError(f"offset {offset} outside recorded data {self.available}")
        if not np.isfinite(cfo) or abs(cfo) > 0.5:
            raise ValueError("CFO must be finite and between -0.5 and 0.5 carrier spacings")
        start = self.nominal+offset
        phase = np.exp(2j*np.pi*cfo*(start+self.bins)/self.n)
        rotation = np.exp(2j*np.pi*offset*self.bins/self.n)
        window = self.linear[start:start+self.n] * phase
        measured = np.fft.fft(window)
        ideal = self.h*self.target*rotation
        # Include the same oscillator error in the ideal periodic input to isolate boundaries.
        ideal_with_cfo = np.fft.fft(np.fft.ifft(ideal) * phase)
        active = self.active
        target = self.target[active]
        channel = self.h[active]
        raw = measured[active] / channel
        timed = raw / rotation[active]
        midpoint = start + (self.n-1)/2
        midpoint_phase = np.exp(2j*np.pi*cfo*midpoint/self.n)
        oracle = np.fft.fft(window*np.conjugate(phase))[active] / channel / rotation[active]
        values = np.full(self.n, complex(np.nan, np.nan))
        values[active] = timed
        errors = [float(abs(values[k]-self.target[k])) if active[k] else None
                  for k in self.bins]
        metrics = {
            "offset": int(offset), "cfo": float(cfo),
            "safe_lo": self.safe[0], "safe_hi": self.safe[1],
            "safe_nominal": self.safe[0] <= offset <= self.safe[1],
            "usable_bins": int(active.sum()),
            "masked_bins": ",".join(map(str, self.bins[~active])),
            "evm_raw": evm(raw, target),
            "evm_timing": evm(timed, target),
            "evm_timing_center": evm(timed/midpoint_phase, target),
            "evm_oracle": evm(oracle, target),
            "boundary_residual": evm(measured, ideal_with_cfo),
            "total_residual": evm(measured, ideal),
        }
        return Observation(metrics, measured, ideal_with_cfo, values, errors)
