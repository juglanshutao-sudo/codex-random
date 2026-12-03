"""A two-second bench sketch. Measurements use a Hann-windowed projection."""
import json
import numpy as np

fs = 48000
t = np.arange(fs * 2) / fs
x, y = (0.7 * np.sin(2 * np.pi * f * t) for f in (396, 561))
window = np.hanning(len(t))

def amplitude(wave, f):
    basis = np.exp(-2j * np.pi * f * t)
    return round(2 * abs(np.dot(wave * window, basis)) / window.sum(), 9)

case = {"sample_rate": fs, "f1": 396, "f2": 561, "expected_sidebands": [165, 957]}
for name, wave in {"x": x, "y": y, "linear": x+y, "product": x*y,
                   "silent_y": x*(y*0)}.items():
    case[name] = {str(f): amplitude(wave, f) for f in (165, 396, 561, 957)}
print(json.dumps(case, indent=2))
