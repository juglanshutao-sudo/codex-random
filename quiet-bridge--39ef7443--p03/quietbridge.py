"""Finite real STFT, paired packet generator, likelihood oracle, and blind estimators."""
import heapq
import math
import time
from dataclasses import dataclass

import numpy as np

LENGTH = 1024
FAMILIES = ("tone", "chirp", "bandnoise")
WINDOWS = ("gaussian", "hann")
METHODS = ("gl", "fast", "heap-fast")


class Transform:
    """Frames centered from zero to N inclusive. Outside [0,N) is known zero."""
    def __init__(self, size=128, hop=32, kind="gaussian"):
        if size not in (64, 128, 256) or hop not in (8, 16, 32, 64) or hop > size // 2:
            raise ValueError("window must be 64/128/256; hop 8/16/32/64 and <= window/2")
        if kind not in WINDOWS:
            raise ValueError(f"window type must be one of {WINDOWS}")
        self.size, self.hop, self.kind = size, hop, kind
        t = np.arange(size) - (size - 1) / 2
        if kind == "gaussian":
            self.gamma = 2 * np.pi * (size / 6)**2
            self.window = np.exp(-np.pi * t**2 / self.gamma)
        else:
            self.gamma = (size - 1)**2 / np.pi
            self.window = np.hanning(size)
        self.indices = np.arange(0, LENGTH + 1, hop)[:, None] + np.arange(size)
        self.weights = np.bincount(self.indices.ravel(),
                                    weights=np.tile(self.window**2, len(self.indices)))
        self.valid = slice(size // 2, size // 2 + LENGTH)

    def analysis(self, x):
        if np.shape(x) != (LENGTH,):
            raise ValueError(f"expected {LENGTH} samples")
        padded = np.pad(x, self.size // 2)
        return np.fft.rfft(padded[self.indices] * self.window, norm="ortho")

    def synthesis(self, frames):
        values = np.fft.irfft(frames, n=self.size, norm="ortho") * self.window
        signal = np.bincount(self.indices.ravel(), weights=values.ravel())
        return signal[self.valid] / self.weights[self.valid]


def generator(seed, stream):
    return np.random.default_rng(np.random.SeedSequence([seed, stream]))


@dataclass
class Packets:
    plus: np.ndarray
    minus: np.ndarray
    masks: tuple


def packets(family, gap, bridge, seed, shape="steady", flip="half"):
    if flip not in ("half", "packet"):
        raise ValueError("flip must be half or packet")
    if family not in FAMILIES or shape not in ("steady", "beating"):
        raise ValueError("unknown family or bridge shape")
    if not isinstance(gap, (int, np.integer)) or not 0 <= gap <= 448 or gap % 2:
        raise ValueError("gap must be even and in [0,448]")
    if not np.isfinite(bridge) or not 0 <= bridge <= 1:
        raise ValueError("bridge amplitude must be finite and in [0,1]")
    if not isinstance(seed, (int, np.integer)) or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in [0,2^32)")
    rng = generator(seed, FAMILIES.index(family))
    burst = 224
    t = np.arange(burst)
    lo, hi = LENGTH // 2 - gap // 2, LENGTH // 2 + gap // 2
    x = np.zeros(LENGTH)
    for side, start in enumerate([lo - burst, hi]):
        f = 0.072 + 0.028 * side + rng.uniform(-0.005, 0.005)
        phase = rng.uniform(0, 2*np.pi)
        if family == "bandnoise":
            spectrum = np.fft.rfft(rng.standard_normal(burst))
            freq = np.fft.rfftfreq(burst)
            spectrum[(freq < f-0.027) | (freq > f+0.027)] = 0
            s = np.fft.irfft(spectrum)
        else:
            drift = 0.065 * (1 if side == 0 else -1) if family == "chirp" else 0
            s = np.cos(2*np.pi*(f*t + drift*t*t/(2*burst)) + phase)
        # Eight-sample edges retain an appreciable positive control at short gaps.
        ramp = np.sin(np.linspace(0, np.pi/2, 9)[:-1])**2
        s /= np.sqrt(np.mean(s*s))
        s[:8] *= ramp
        s[-8:] *= ramp[::-1]
        x[start:start+burst] = s
    idx = np.arange(lo, hi)
    bridge_wave = np.cos(2*np.pi*0.086*idx + rng.uniform(0, 2*np.pi))
    if shape == "beating":
        bridge_wave *= 0.55 + 0.45*np.cos(2*np.pi*(idx-LENGTH//2)/71 + 0.8)
    x[idx] = bridge * bridge_wave
    y = x.copy()
    boundary = LENGTH//2 if flip == "half" else hi
    y[boundary:] *= -1
    return Packets(x, y, (slice(lo-burst+8, lo-8), slice(hi+8, hi+burst-8)))


def distance_model(mu_plus, mu_minus, sigma):
    if not np.isfinite(sigma) or sigma < 0:
        raise ValueError("sigma must be finite and nonnegative")
    d = float(np.linalg.norm(mu_plus - mu_minus))
    tie = d <= 1e-12 * max(1., float(np.linalg.norm(mu_plus)), float(np.linalg.norm(mu_minus)))
    if tie:
        return d, True, 0.5
    return d, False, 0.5*math.erfc(d / (2*sigma*math.sqrt(2))) if sigma else 0.


def decide(observation, mu_plus, mu_minus, tie_rng, tie):
    if tie:
        return int(tie_rng.choice([-1, 1]))
    score = np.sum((observation - (mu_plus + mu_minus)/2)*(mu_plus - mu_minus))
    if score == 0:
        return int(tie_rng.choice([-1, 1]))
    return 1 if score > 0 else -1


def simulate_oracle(mu_plus, mu_minus, sigma, count, rng):
    """Draw noisy bins where means differ; identical bins cancel in likelihood ratio."""
    d, tie, expected = distance_model(mu_plus, mu_minus, sigma)
    truth = np.resize([-1, 1], count)
    rng.shuffle(truth)
    if tie:
        predictions = rng.choice([-1, 1], size=count)
    else:
        active = mu_plus != mu_minus
        a, b = mu_plus[active], mu_minus[active]
        errors = rng.standard_normal((count, len(a))) * sigma
        y = np.where(truth[:, None] > 0, a, b) + errors
        scores = np.sum((y-(a+b)/2)*(a-b), axis=1)
        predictions = np.where(scores > 0, 1, -1)
        ties = scores == 0
        predictions[ties] = rng.choice([-1, 1], size=ties.sum())
    return d, tie, expected, int(np.sum(truth != predictions))


def heap_phase(mag, tr):
    """Centered Gaussian phase derivatives on the (frame, frequency) grid."""
    peak = float(mag.max())
    if peak == 0:
        return np.ones_like(mag, dtype=complex)
    logmag = np.log(np.maximum(mag, peak*1e-10))
    dt, df = np.gradient(logmag)
    frame_step = tr.hop*(tr.size/tr.gamma*df + 2*np.pi*np.arange(mag.shape[1])/tr.size)
    freq_step = -tr.gamma/(tr.size*tr.hop)*dt
    valid = mag > peak*1e-5
    phase = np.zeros_like(mag)
    seen = ~valid
    centers = np.argsort(-mag.ravel(), kind="stable")
    rows, cols = mag.shape
    for flat in centers:
        i, j = divmod(int(flat), cols)
        if seen[i, j]:
            continue
        heap = [(-mag[i, j], i, j)]
        seen[i, j] = True
        while heap:
            _, r, k = heapq.heappop(heap)
            for nr, nk, grad, step in ((r-1,k,frame_step,-1), (r+1,k,frame_step,1),
                                       (r,k-1,freq_step,-1), (r,k+1,freq_step,1)):
                if not (0 <= nr < rows and 0 <= nk < cols) or seen[nr, nk]:
                    continue
                phase[nr, nk] = phase[r,k] + step*(grad[r,k]+grad[nr,nk])/2
                seen[nr,nk] = True
                heapq.heappush(heap, (-mag[nr,nk], nr, nk))
    # Local FFT origin is the first window sample rather than its center.
    phase -= 2*np.pi*np.arange(cols)*(tr.size-1)/(2*tr.size)
    return real_endpoints(np.exp(1j*phase))


def real_endpoints(unit):
    unit[:, [0, -1]] = np.where(unit[:, [0, -1]].real >= 0, 1., -1.)
    return unit


def reconstructions(mag, tr, method, seed, checkpoints):
    if method not in METHODS:
        raise ValueError("unknown estimator")
    begin = time.perf_counter()
    if method == "heap-fast":
        unit = heap_phase(mag, tr)
    else:
        unit = real_endpoints(np.exp(2j*np.pi*generator(seed, 15).random(mag.shape)))
    init_ms = 1000*(time.perf_counter()-begin)
    previous = None
    for step in range(1, max(checkpoints)+1):
        wave = tr.synthesis(mag*unit)
        consistent = tr.analysis(wave)
        if step in checkpoints:
            yield step, wave, consistent, init_ms
        projected = consistent
        if previous is not None and method != "gl":
            projected = consistent + 0.99*(consistent-previous)
        previous = consistent
        norm = np.abs(projected)
        unit = np.divide(projected, norm, where=norm>0, out=np.ones_like(projected))


def metrics(x, truth, masks):
    dots = [float(x[s] @ truth[s]) for s in masks]
    norm = np.linalg.norm(truth)
    whole = min(np.linalg.norm(x-truth), np.linalg.norm(x+truth))/norm
    independent = np.sqrt(sum(min(np.sum((x[s]-truth[s])**2), np.sum((x[s]+truth[s])**2))
                              for s in masks)/sum(np.sum(truth[s]**2) for s in masks))
    return dict(correct=float(0.5 if min(map(abs, dots)) == 0 else dots[0]*dots[1]>0),
                global_error=float(whole), burst_error=float(independent))
