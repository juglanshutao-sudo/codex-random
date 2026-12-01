"""Feasibility probe. Three overlapping attacks, measured before mastering."""
import hashlib
import numpy as np

rate = 24000
t = np.arange(rate) / rate
frequencies = [196, 393, 471, 787, 1180]
weights = [0.45, 0.9, 0.28, 0.48, 0.19]
voice = sum(w * np.sin(2 * np.pi * f * t) * np.exp(-t * (2 + i))
            for i, (f, w) in enumerate(zip(frequencies, weights)))
voice *= np.minimum(1, t / .003)
mix = np.zeros(rate + 2400)
for frame in [0, 1200, 2400]:
    mix[frame:frame + rate] += voice
peak = np.max(np.abs(mix))
master = np.rint(mix / peak * 29000).astype('<i2')
bins = np.abs(np.fft.rfft(voice * np.hanning(rate)))
peaks = [int(np.argmax(bins[f-3:f+4])) + f - 3 for f in frequencies]
print(f"peak before gain={peak:.4f}; PCM peak={abs(master).max()}; modes Hz={peaks}")
print("PCM SHA-256", hashlib.sha256(master.tobytes()).hexdigest())
assert peak > 1 and abs(master).max() == 29000 and peaks == frequencies
