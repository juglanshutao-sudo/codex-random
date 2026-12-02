"""V0. Can a sampled, water-dependent mode be resolved independently by FFT?"""
import numpy as np

rate = 24000
t = np.arange(rate * 2) / rate
for fill in (0.0, 0.5, 1.0):
    f = 440 / np.sqrt(1 + .55 * fill ** 2)
    z = np.sin(2 * np.pi * f * t) + .12 * np.sin(2 * np.pi * 2.69 * f * t)
    spec = abs(np.fft.rfft(z * np.hanning(len(z))))
    measured = np.argmax(spec) * rate / len(z)
    print(f"fill={fill:.1f} expected={f:.3f}Hz observed={measured:.3f}Hz")
    assert abs(measured - f) <= .26
