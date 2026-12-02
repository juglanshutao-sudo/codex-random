"""Single-record and batched Welch magnitude-squared coherence."""
from dataclasses import dataclass
import math
import numpy as np
from scipy.signal import get_window, lfilter


@dataclass(frozen=True)
class Setup:
    n: int = 256
    length: int = 64
    hop: int = 16
    bin: int = 8
    window: str = "hann"
    alpha: float = 0.05

    def __post_init__(self):
        if self.length < 3 or not 1 <= self.hop <= self.length:
            raise ValueError("require segment length >= 3 and hop between 1 and segment length")
        if self.n < self.length + self.hop:
            raise ValueError("need at least two complete segments")
        if not 0 < self.bin < self.length / 2:
            raise ValueError("select an interior positive Fourier bin")
        if self.window not in ("hann", "boxcar", "hamming"):
            raise ValueError("choose hann, boxcar, or hamming")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must lie between zero and one")

    @property
    def k(self):
        return (self.n - self.length) // self.hop + 1

    @property
    def taper(self):
        return get_window(self.window, self.length, fftbins=True)

    def thresholds(self):
        w = self.taper
        d = 1.0
        for lag in range(1, min(self.k, 1 + (self.length - 1) // self.hop)):
            shift = lag * self.hop
            overlap = w[:-shift] @ w[shift:] / (w @ w)
            d += 2 * (1 - lag / self.k) * overlap**2
        effective = self.k / d
        def critical(k):
            return -math.expm1(math.log(self.alpha) / (k - 1))
        return effective, critical(self.k), critical(effective)


def segment_fft(pair, setup):
    pair = np.asarray(pair, dtype=float)
    if pair.shape[-2:] != (2, setup.n) or not np.isfinite(pair).all():
        raise ValueError("expected two finite equal-length channels")
    # Independent rescaling protects the dimensionless ratio at extreme amplitudes.
    scale = np.max(abs(pair), axis=-1, keepdims=True)
    unit = np.divide(pair, scale, out=np.zeros_like(pair), where=scale > 0)
    frames = np.lib.stride_tricks.sliding_window_view(unit, setup.length, axis=-1)
    return np.fft.rfft(frames[..., ::setup.hop, :] * setup.taper, axis=-1)


def coherence(z):
    x, y = z[..., 0, :, :], z[..., 1, :, :]
    numerator = abs(np.sum(x.conj() * y, axis=-2))**2
    denominator = np.sum(abs(x)**2, axis=-2) * np.sum(abs(y)**2, axis=-2)
    values = np.divide(numerator, denominator, out=np.full_like(numerator, np.nan), where=denominator > 0)
    return np.clip(values, 0, 1)


def records(rng, count, n, phi, coupling):
    if not abs(phi) < 1 or not 0 <= coupling <= 1:
        raise ValueError("require |phi| < 1 and 0 <= coupling <= 1")
    pair = rng.standard_normal((count, 2, n))
    if phi:
        pair[..., 1:] *= math.sqrt(1 - phi**2)
        pair = lfilter([1.0], [1.0, -phi], pair, axis=-1)
    pair[:, 1] = coupling * pair[:, 0] + math.sqrt(1 - coupling**2) * pair[:, 1]
    return pair
