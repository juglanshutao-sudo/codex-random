"""Measure DFT amplitude scalloping and two-tone separation on known signals."""
import csv

import numpy as np
from scipy.signal import windows

N, TONES = 256, 40


def window_tapers():
    return {"rect": np.ones(N), "hann": windows.hann(N, sym=False),
            "flat": windows.flattop(N, sym=False)}


def tone(frequency, phase=0):
    """Frequency in native DFT bins, phase in radians."""
    return np.exp(1j * (2*np.pi*frequency*np.arange(N)/N + phase))


def magnitude(signal, window, pad):
    return np.abs(np.fft.fft(signal*window, n=N*pad)) / window.sum()


def amplitude(signal, window, pad, frequency):
    spec = magnitude(signal, window, pad)
    lo, hi = int(np.floor(frequency*pad)), int(np.ceil(frequency*pad))
    return float(spec[lo:hi+1].max())


def db(value):
    return 20*np.log10(np.maximum(value, 1e-300))


def write_table(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def calibration():
    rows = []
    for name, window in window_tapers().items():
        for offset in np.linspace(0, 0.5, 33):
            freq = TONES + offset
            signal = tone(freq)
            for pad in (1, 16):
                estimate = amplitude(signal, window, pad, freq)
                rows.append((name, float(offset), pad, f"{estimate:.9f}", f"{db(estimate):.9f}"))
    return rows


