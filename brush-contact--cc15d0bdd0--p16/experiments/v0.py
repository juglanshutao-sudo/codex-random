"""Probe one second of constant motion, with identical excitation for each pair."""
import json

import numpy as np
from scipy.signal import butter, sosfilt, welch

rate = 24000
raw = np.random.default_rng(831).normal(size=rate)
low = sosfilt(butter(2, [450, 1550], btype="band", fs=rate, output="sos"), raw)
high = sosfilt(butter(2, [3300, 7600], btype="band", fs=rate, output="sos"), raw)

def probe(signal):
    freq, power = welch(signal, rate, nperseg=512)
    return {"rms": round(np.sqrt(np.mean(signal**2)), 5),
            "centroid_hz": round(float(freq @ power / power.sum()), 1) if power.sum() else None}

def stroke(direction, pressure):
    return pressure * (low + (0.55 + 0.35 * direction) * high)

print(json.dumps({"rate": rate, "seed": 831, "baseline_out": probe(raw), "baseline_back": probe(raw),
                  "out": probe(stroke(1, 0.6)), "back": probe(stroke(-1, 0.6)),
                  "lift": probe(stroke(-1, 0))}, indent=2))
