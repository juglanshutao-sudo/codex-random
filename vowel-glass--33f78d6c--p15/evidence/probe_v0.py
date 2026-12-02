"""V0 probe: excite a moving 92-Hz bandwidth pole with seeded white noise."""
import json
import numpy as np
from scipy.signal import lfilter, welch

sr = 24000
time = np.arange(3 * sr) / sr
u = np.clip(time - 1, 0, 1)
center = 600 + (1850 - 600) * u**2 * (3 - 2 * u)
angle = np.exp(2j * np.pi * np.cumsum(center / sr))
pole = np.exp(-np.pi * 92 / sr)
noise = np.random.default_rng(29).normal(size=time.size)
band = 2 * (angle * lfilter([1 - pole], [1, -pole], noise * angle.conj())).real
peaks = []
for begin in (0.1, 2.1):
    f, p = welch(band[int(begin*sr):int((begin+.8)*sr)], sr, nperseg=2048)
    peaks.append(round(float(f[np.argmax(p)]), 2))
metrics = dict(target_hz=[600,1850], measured_peaks_hz=peaks,
               max_center_step_hz=round(float(np.max(np.diff(center))),5),
               finite=bool(np.isfinite(band).all()))
print(json.dumps(metrics, indent=2))
assert max(abs(a-b) for a,b in zip(peaks, [600,1850])) < 92
assert metrics['max_center_step_hz'] < .1 and metrics['finite']
