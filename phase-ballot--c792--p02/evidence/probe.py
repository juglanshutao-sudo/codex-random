"""V0 calibration. This deliberately uses the unguarded textbook vertex."""
import numpy as np

print("V0 deterministic calibration probes, independent of registered study seed and length")
n = 128
bins = np.arange(n)
for window_name, weights in [("rectangular", np.ones(n)), ("hann", np.sin(np.pi * bins / n) ** 2)]:
    for offset in [0, 0.23]:
        signal = 0.8 * np.cos(2 * np.pi * (19 + offset) * bins / n + 1.3)
        magnitude = abs(np.fft.rfft(signal * weights))
        peak = int(np.argmax(magnitude))
        left, center, right = np.log(np.maximum(magnitude[peak - 1:peak + 2], np.finfo(float).tiny))
        delta = 0.5 * (left - right) / (left - 2 * center + right)
        print(f"{window_name:11} truth={19 + offset:.4f} peak={peak} vertex={peak + delta:.6f} "
              f"gain={np.mean(weights):.2f} amplitude={2 * magnitude[peak] / weights.sum():.6f}")
