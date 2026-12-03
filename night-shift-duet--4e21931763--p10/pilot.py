"""V0: recover key pitch and strike rate from two mono phrases (Python + NumPy)."""
import json
import numpy as np

RATE = 24000
results = []
for label, low, high, step in [('desk', 293.66, 329.63, .220), ('reply', 174.61, 698.46, .115)]:
    samples = np.zeros(round(12 * step * RATE))
    for i in range(12):
        freq = (low, high)[i % 2]
        t = np.arange(round(.09 * RATE)) / RATE
        key = .53 * np.sin(2 * np.pi * freq * t) * np.exp(-t / .041)
        key += .23 * np.sin(2 * np.pi * 2550 * t) * np.exp(-t / .004)
        j = round(i * step * RATE)
        samples[j:j + len(t)] += key
    pcm = np.round(32767 * samples).astype('<i2')
    times = np.flatnonzero(np.abs(pcm) > 2800)
    strikes = times[np.r_[True, np.diff(times) > .026 * RATE]]
    pitches = []
    for j in strikes:
        segment = pcm[j + 120:j + 1680] * np.hanning(1560)
        magnitude = np.abs(np.fft.rfft(segment, 16384))
        pitches.append(np.argmax(magnitude[55:650]) * RATE / 16384 + 55 * RATE / 16384)
    gap = 12 * np.log2(np.median(pitches[1::2]) / np.median(pitches[::2]))
    assert len(strikes) == 12 and abs(np.median(np.diff(strikes)) / RATE - step) < .002
    assert abs(gap - 12 * np.log2(high / low)) < .15
    results.append(dict(condition=label, measured_onsets=len(strikes),
                        median_interval_ms=round(1000 * np.median(np.diff(strikes)) / RATE, 2),
                        measured_register_gap_semitones=round(gap, 2)))
print(json.dumps(results, indent=2))
