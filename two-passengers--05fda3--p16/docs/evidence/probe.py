"""V0 independent calibration. Run python docs/evidence/probe.py."""
import math
import numpy as np
from scipy.signal import butter, sosfilt

fs = 24000
def pulse(x):
    distance = abs(x)
    pan = np.clip(x / math.hypot(x, 1), -1, 1)
    angle = (pan + 1) * math.pi / 4
    out = np.zeros((600, 2))
    out[round(distance / 343 * fs)] = np.array([math.cos(angle), math.sin(angle)]) / distance
    return out

a, b = pulse(1), pulse(6)
i, j = (np.argmax(np.sum(q*q, axis=1)) for q in (a, b))
print("rate", fs, "arrivals", i, j, "observed/expected spacing", j-i, (6-1)/343*fs)
print("baseline max error", np.max(abs(a-pulse(1))), "mirror max error", np.max(abs(a[:,::-1]-pulse(-1))))
assert abs(j-i-(6-1)/343*fs) <= 1 and np.allclose(a[:,::-1], pulse(-1))
t = np.arange(fs)/fs
def reduction(f):
    wave = np.sin(2*np.pi*f*t)
    filtered = sosfilt(butter(2, 890, fs=fs, output="sos"), wave)
    return 10*math.log10(np.sum(filtered**2)/np.sum(wave**2))
delta = reduction(4000)-reduction(200)
print("door 4k/200 Hz change dB", round(delta,3))
assert delta < -8
