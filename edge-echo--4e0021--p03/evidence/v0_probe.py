"""V0 feasibility check. Run from the project root."""
import json

import numpy as np
from scipy import signal

n = 32
t = np.arange(n)
crop = np.sin(2*np.pi*0.027*t) + 0.30*np.cos(2*np.pi*0.19*t)
sos = signal.butter(4, 0.06, output="sos")
b, a = signal.butter(4, 0.06)

def reference(shift, guard):
    x = np.r_[np.full(guard, crop[0]+shift), crop, np.full(guard, crop[-1]+shift)]
    return signal.sosfiltfilt(sos, x)[guard:guard+n]

upper, lower = (reference(s, 1024) for s in (1, -1))
gap = abs(upper-lower)/2
idx = int(np.argmax(gap))
assert gap[idx] > 0.20
gust = signal.filtfilt(b, a, crop, method="gust")
print(json.dumps({
    "length": n, "order": 4, "cutoff_nyquist": 0.06, "phase_cycles": 0,
    "witness_index": idx, "crop_only_gust": float(gust[idx]),
    "upper_reference": float(upper[idx]), "lower_reference": float(lower[idx]),
    "unavoidable_worst_history_error_at_index": float(gap[idx]),
    "max_context_doubling_change": max(
        float(np.max(abs(reference(s, 512)-reference(s, 1024)))) for s in (1, -1)),
}, indent=2))
