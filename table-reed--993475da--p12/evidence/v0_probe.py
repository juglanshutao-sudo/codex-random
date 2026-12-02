"""Feasibility gate. Compare decoded PCM to an independent sinusoidal projection."""
import json
import math
import struct
import tempfile
import wave
from pathlib import Path

import numpy as np

size = 1024
amplitude, phase = 0.35, 83
cycle = [amplitude * math.sin(2 * math.pi * 7 * j / size + math.radians(phase))
         for j in range(size)]
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "frame.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", ""))
        wav.writeframes(struct.pack("<" + "h" * size, *(round(y * 32767) for y in cycle)))
    with wave.open(str(path)) as wav:
        read = np.frombuffer(wav.readframes(size), "<i2").astype(float) / 32767
measured = 2j * np.fft.rfft(read)[7] / size
rate, note = 48000, 5000
t = np.arange(rate) / rate
low = 0.45 * np.sin(2 * np.pi * note * t)
aliased = low + 0.30 * np.sin(2 * np.pi * 7 * note * t)
bin_amplitude = lambda y: float(2 * abs(np.fft.rfft(y)[13000]) / rate)
metrics = dict(samples=size, amplitude_error=abs(abs(measured) - amplitude),
               phase_error_deg=abs(np.angle(measured, deg=True) - phase),
               naive_fold_13000_hz=bin_amplitude(aliased),
               pruned_fold_13000_hz=bin_amplitude(low))
print(json.dumps(metrics, indent=2))
assert metrics["amplitude_error"] < 2e-5 and metrics["phase_error_deg"] < 0.01
assert metrics["naive_fold_13000_hz"] > 0.299 and metrics["pruned_fold_13000_hz"] < 1e-10
