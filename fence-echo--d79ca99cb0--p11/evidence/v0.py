"""Run from the project root using python -m evidence.v0."""
import numpy as np
from scatter import arrivals, deposit, RATE

direct, echoes = arrivals((0, 0), (6, 0), [(3, 4)])
t, gain = echoes[0]
assert abs(direct[0] - 6 / 343) < 1e-15
assert abs(t - 10 / 343) < 1e-15
wave = np.zeros(1500)
deposit(wave, np.array([1.0]), RATE * t, gain)
idx = np.flatnonzero(wave)
centre = np.dot(idx, wave[idx]) / wave.sum()
assert abs(centre - 480000 / 343) < 1e-10
print(f"3–4–5 plus 3–4–5 : direct {1000*direct[0]:.6f} ms; bounce {t*1000:.6f} ms")
print(f"two samples {idx.tolist()}, centroid {centre:.9f} = expected {480000/343:.9f}")

_, branch = arrivals((0, 2), (0, 2), [(n*0.36, 0) for n in range(48)])
delays = np.diff([v[0] for v in branch])
assert np.all(np.diff(delays)>0)
print(f"regular one-sided row, first vs last interval {delays[0]*1000:.4f} and {delays[-1]*1000:.4f} ms, final repetition interval implies {1/delays[-1]:.2f} Hz")
