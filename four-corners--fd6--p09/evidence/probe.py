"""V0 experiment. Can the two staggered pitch series be recovered from PCM?"""
import json
import numpy as np

rate = 12000
step = 0.5
intervals = [0, 2, 4, 7]
times = [0, 1.5, 2, 3, 4]
rows = []
for home in (55, 58):
    sound = np.zeros(round(8 * step * rate))
    for delay, register in [(0, 0), (2, 12)]:
        for i, interval in enumerate(intervals):
            start = round((delay + times[i]) * step * rate)
            stop = round((delay + times[i + 1]) * step * rate)
            freq = 440 * 2 ** ((home + register + interval - 69) / 12)
            t = np.arange(stop - start) / rate
            sound[start:stop] += 0.3 * np.sin(2 * np.pi * freq * t)
    pcm = np.round(sound * 32767).astype('<i2').astype(float)
    for delay, register in [(0, 0), (2, 12)]:
        matches = 0
        least = 1000
        for i, interval in enumerate(intervals):
            start = round((delay + times[i] + 0.04) * step * rate)
            clip = pcm[start:start + 2100] * np.hanning(2100)
            t = np.arange(clip.size) / rate
            freq = 440 * 2 ** ((home + register + interval - 69) / 12)
            def power(semitones):
                return abs(np.sum(clip * np.exp(-2j*np.pi*freq*2**(semitones/12)*t)))
            ratio = power(0) / max(power(-1), power(1))
            matches += int(ratio > 2)
            least = min(least, ratio)
        rows.append(dict(tonic_midi=home, entry_beat=delay, matches=matches,
                         frames_per_check=2100, worst_ratio=round(float(least), 2)))
assert all(r['matches'] == 4 for r in rows)
print(json.dumps(rows, indent=2))
