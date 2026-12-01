"""Run the two-lag diagnostic recorded before the full study."""
import numpy as np

t = np.arange(1024) / 16000
for odd in (0, 0.06, 0.35):
    x = np.sin(2*np.pi*440*t) + odd*np.sin(2*np.pi*660*t)
    d = np.array([np.sum((x[:720] - x[k:k+720])**2) for k in range(251)])
    y = d[1:] * np.arange(1, 251) / np.cumsum(d[1:])
    print(f"{odd:.2f} {y[35]:.5f} {y[72]:.5f}")
