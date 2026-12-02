"""Measure the reviewer's upper-register stress case in two rings of its tail."""
import sys
import wave

import numpy as np

with wave.open(sys.argv[1]) as stream:
    rate = stream.getframerate()
    left = np.frombuffer(stream.readframes(stream.getnframes()), "<i2").reshape(-1, 2)[:, 0] / 32768
bins = np.fft.rfftfreq(8192, 1/rate)
for start in (.05, .25):
    window = left[round(start * rate):round((start+.1) * rate)]
    power = abs(np.fft.rfft(window * np.hanning(len(window)), n=8192))**2
    bass = power[bins < 40].sum()/power.sum()
    fundamental = power[abs(bins-2093) < 60].sum()/power.sum()
    print(f"{start:.2f}s rms={np.mean(window**2)**.5:.5f} below40={bass:.7f} fundamental={fundamental:.5f}")
    assert bass < .001 and fundamental > .5
