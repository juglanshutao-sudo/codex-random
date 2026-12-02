"""Optional comparison using SciPy's spectral estimation and WAV reader.

Run in the project root: python evidence/check_reference.py
"""
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

for master in sorted(Path("examples").glob("*/edition.wav")):
    rate, pcm = wavfile.read(master)
    layout = json.loads(master.with_name("layout.json").read_text())
    tokens = master.parent.with_suffix(".pgm").read_text().split()
    width, height, maximum = map(int, tokens[1:4])
    score = np.array(tokens[4:], dtype=float).reshape(height, width)/maximum
    window = 256
    hop = layout["samples_per_column"]
    # Each example center is at least one window radius from an edge fade.
    indices = np.arange(width)[:, None]*hop + hop//2 + np.arange(-128, 128)
    frames = pcm[indices].astype(float)/32767
    frequency, _, spectrum = signal.stft(frames, fs=rate, window="hann", nperseg=window,
                                          noverlap=0, boundary=None, padded=False)
    carriers = 8+3*np.arange(height-1,-1,-1)
    amplitude = (2*np.abs(spectrum[:,carriers,0])/layout["gain"]).T
    assert np.all(frequency[carriers] == 256+96*np.arange(height-1,-1,-1))
    error = np.abs(amplitude-score)
    metrics = json.loads(master.with_name("metrics.json").read_text())
    for key, value in (("normalized_mae", error.mean()), ("worst_error", error.max())):
        assert abs(metrics["measured_magnitude"][key]-value) < 1e-12
    print(master.parent.name, "SciPy STFT worst normalized error", error.max())
