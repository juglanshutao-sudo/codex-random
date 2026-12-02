"""Frozen causal F0 estimator and evidence measurements. All channels are mono."""
from __future__ import annotations

import numpy as np

RATE = 16_000
WINDOW = 1024
HOP = 160
NFRAMES = 9
MIN_LAG = 18
MAX_LAG = 266
FAMILIES = ("inverse", "inverse_square", "exponential", "formant")
FREQUENCIES = (110, 155, 220, 310, 400)
SNRS = (0, 10, 20)
ATTENUATIONS = (0, -6, -18, -30)
FEATURES = ("nccf_peak", "margin_half_f", "margin_double_f", "yin_octaves",
            "all_half_diff", "all_double_diff", "odd_half_diff", "odd_double_diff")


def synth(family, f0, snr_db, odd_db, repeat, master_seed=54173):
    """Independent deterministic noise and phases for each factor combination."""
    key = [master_seed, FAMILIES.index(family), int(f0), int(100 + snr_db),
           int(100 + odd_db), int(repeat)]
    rng = np.random.default_rng(key)
    k = np.arange(1, min(24, int((RATE / 2 - 1) // f0)) + 1)
    freq = k * f0
    if family == "inverse":
        amps = 1 / k
    elif family == "inverse_square":
        amps = 1 / k**2
    elif family == "exponential":
        amps = np.exp(-k / 4)
    else:
        amps = (0.15 + np.exp(-0.5 * ((freq - 690) / 160)**2)
                + 0.7 * np.exp(-0.5 * ((freq - 1700) / 270)**2)) / np.sqrt(k)
    amps[k % 2 == 1] *= 10**(odd_db / 20)
    t = np.arange(WINDOW + (NFRAMES - 1) * HOP) / RATE
    wave = (amps[:, None] * np.sin(2 * np.pi * freq[:, None] * t
                                  + rng.uniform(0, 2*np.pi, len(k))[:, None])).sum(0)
    noise = rng.normal(size=t.size)
    return wave + noise * np.sqrt(np.mean(wave**2) / np.mean(noise**2)) * 10**(-snr_db / 20)


def _refine(values, idx):
    rows = np.arange(len(idx))
    left, mid, right = (values[rows, idx + offset] for offset in (-1, 0, 1))
    den = left - 2*mid + right
    offset = np.divide(0.5*(left-right), den, where=np.abs(den)>1e-12,
                       out=np.zeros_like(den))
    return np.clip(idx + np.clip(offset, -0.5, 0.5), MIN_LAG, MAX_LAG)


def _sample(matrix, positions):
    """Linear interpolation of each row on a shared integer grid."""
    positions = np.clip(positions, 0, matrix.shape[1]-1)
    lo = positions.astype(int)
    row = np.arange(matrix.shape[0]).reshape((-1,) + (1,)*(positions.ndim-1))
    left = matrix[row, lo]
    right = matrix[row, np.minimum(lo + 1, matrix.shape[1]-1)]
    return left + (positions-lo)*(right-left)


def _contrast(power, candidate, rival, orders):
    def evidence(freq):
        center = freq[:, None] * orders[None, :]
        flank = 0.33 * freq[:, None]
        bins = 2048 / RATE
        noise = power.max(axis=1, keepdims=True)*1e-10 + 1e-24
        at = _sample(power, center*bins)
        side = (_sample(power, (center-flank)*bins) + _sample(power, (center+flank)*bins))/2
        return np.log((at + noise)/(side + noise)), center + flank < RATE/2
    a, va = evidence(candidate)
    b, vb = evidence(rival)
    mask = va & vb
    return ((a - b)*mask).sum(axis=1) / np.maximum(1, mask.sum(axis=1))


def analyze(wave):
    """Return endpoint seconds, F0 Hz, features, valid-AC frame; no future data."""
    wave = np.asarray(wave, dtype=float)
    if wave.ndim != 1 or len(wave) < WINDOW or not np.isfinite(wave).all():
        raise ValueError("need finite mono audio and at least 1024 samples")
    frames = np.lib.stride_tricks.sliding_window_view(wave, WINDOW)[::HOP]
    frames = frames - frames.mean(axis=1, keepdims=True)
    valid = np.mean(frames**2, axis=1) > 1e-12
    # Correlate with zero padding so wrapped samples cannot contribute.
    fft = np.fft.rfft(frames, n=2048)
    ac = np.fft.irfft(fft*fft.conj(), n=2048).real[:, :2*MAX_LAG+2]
    prefix = np.pad(np.cumsum(frames**2, axis=1), ((0, 0), (1, 0)))
    lag = np.arange(ac.shape[1])
    denom = np.sqrt(np.maximum(0, prefix[:, WINDOW-lag]*(prefix[:, -1:] - prefix[:, lag])))
    corr = np.divide(ac, denom, out=np.zeros_like(ac), where=denom>1e-20)
    bound = np.arange(MIN_LAG, MAX_LAG+1)
    vals = corr[:, bound]
    peaks = (vals >= corr[:, bound-1]) & (vals > corr[:, bound+1]) & (vals>0)
    high = np.where(peaks, vals, -np.inf).max(axis=1, keepdims=True)
    chosen = np.argmax(peaks & (vals >= 0.92*high), axis=1)
    chosen = np.where(peaks.any(axis=1), chosen, vals.argmax(axis=1)) + MIN_LAG
    period = _refine(corr, chosen)
    fhat = RATE/period
    peak = _sample(corr, period)
    # YIN cumulative mean-normalized squared difference, fixed 512-sample overlap.
    base = frames[:, :WINDOW//2]
    yac = np.fft.irfft(fft*np.fft.rfft(base, n=2048).conj(), n=2048)[:, :MAX_LAG+2]
    yl = np.arange(yac.shape[1])
    diff = np.maximum(0, prefix[:, WINDOW//2:WINDOW//2+1]
                      + prefix[:, yl + WINDOW//2] - prefix[:, yl] - 2*yac)
    cmnd = np.ones_like(diff)
    np.divide(diff[:, 1:]*yl[1:], np.cumsum(diff[:, 1:], axis=1),
              out=cmnd[:, 1:], where=np.cumsum(diff[:, 1:], axis=1)>1e-20)
    yc = cmnd[:, bound]
    trough = (yc <= cmnd[:, bound-1]) & (yc < cmnd[:, bound+1]) & (yc < 0.15)
    yi = np.where(trough.any(axis=1), np.argmax(trough, axis=1), yc.argmin(axis=1)) + MIN_LAG
    features = [peak, peak-_sample(corr, period*2), peak-_sample(corr, period/2),
                np.abs(np.log2(_refine(cmnd, yi)/period))]
    power = np.abs(np.fft.rfft(frames*np.hanning(WINDOW), n=2048))**2
    for orders in (np.arange(1, 5), np.arange(1, 8, 2)):
        features += [_contrast(power, fhat, fhat*factor, orders) for factor in (0.5, 2)]
    endpoints = (WINDOW + HOP*np.arange(len(frames)))/RATE
    return endpoints, fhat, np.column_stack(features), valid


def cents_and_events(fhat, f0):
    cents = 1200*np.log2(np.asarray(fhat)/f0)
    return cents, np.abs(np.abs(cents)-1200) < 50
