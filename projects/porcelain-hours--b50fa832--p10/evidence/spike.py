"""V0 feasibility study: 45 seconds of overlapping modal attacks in six seats."""
import hashlib
import json
import random
import numpy as np
from scipy.signal import resample_poly

RATE = 24000
t = np.arange(RATE * 3) / RATE


def sketch(seed):
    rng = random.Random(seed)
    mix = np.zeros((45 * RATE, 2))
    for i in range(146):
        seat = i % 6
        onset = (i * .287 + rng.uniform(.02, .075))
        f = (146.83, 220, 293.66, 440, 587.33, 880)[seat]
        sound = sum(np.sin(2 * np.pi * f * r * t) * np.exp(-t * (2 + k))
                    / (1 + k) for k, r in enumerate((1, 2.67, 4.31, 6.93)))
        start = int(onset * RATE)
        n = min(len(t), len(mix) - start)
        pan = .2 + .12 * seat
        mix[start:start+n] += (.93 * rng.uniform(.6, 1) * sound[:n, None]
                               * np.sqrt([1-pan, pan]))
    envelope = np.sqrt(np.mean(mix.reshape(45, RATE, 2)**2, axis=(1, 2)))
    return {"seed": seed, "float_hash": hashlib.sha256(mix.tobytes()).hexdigest(),
            "true_peak_dbfs": round(20*np.log10(abs(resample_poly(mix, 4, 1)).max()), 3),
            "one_second_rms": envelope.round(5).tolist()}


if __name__ == "__main__":
    print(json.dumps([sketch(seed) for seed in (73, 811, 2601)], indent=2))
