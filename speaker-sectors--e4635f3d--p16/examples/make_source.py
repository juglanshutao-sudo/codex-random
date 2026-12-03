"""Build the supplied 5.6 s mono cue, deterministic integer PCM with headroom."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile

rate = 24000
t = np.arange(round(5.6 * rate)) / rate
x = 0.065 * np.sin(2 * np.pi * 110 * t) * (0.8 + 0.2 * np.cos(2 * np.pi * 0.25 * t))
for i, f in enumerate([220, 330, 392, 294, 440, 330, 262, 392] * 2):
    u = np.maximum(t - i * 0.35, 0)
    env = (1 - np.exp(-130 * u)) * np.exp(-6.4 * u)
    x += env * (0.39 * np.sin(2*np.pi*f*u) + 0.09 * np.sin(2*np.pi*f*2.01*u))
x *= np.clip(t / 0.025, 0, 1) * np.clip((5.6 - t) / 0.09, 0, 1)
wavfile.write(Path(__file__).with_name("cue.wav"), rate, np.rint(x * 32767).astype(np.int16))
