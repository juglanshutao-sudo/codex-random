"""V0. A two-second dry edge tests interval compression and an exact cut."""
import csv
import json
import wave
from pathlib import Path

import numpy as np


def main():
    sample_rate, count = 16000, 19
    end = 2.50
    frames = np.rint(sample_rate * (end - 2 * (1 - np.arange(count + 1) / count) ** 2)).astype(int)
    path = Path(__file__).resolve().parent / "evidence/v0"
    audio = np.zeros((sample_rate * 3, 2))
    for index, onset in enumerate(frames[:-1]):
        size = min(round(.085 * sample_rate), frames[-1] - onset)
        t = np.arange(size) / sample_rate
        click = .55 * np.exp(-t / .017) * np.sin(2 * np.pi * 1573 * t)
        pan = .18 + .64 * index / count
        audio[onset:onset + size] += np.outer(click, [np.sqrt(1-pan), np.sqrt(pan)])
    with wave.open(str(path / "clock.wav"), "wb") as wav:
        wav.setparams((2, 2, sample_rate, 0, "NONE", "not compressed"))
        wav.writeframes(np.rint(audio * 32767).astype("<i2").tobytes())
    with (path / "clock.csv").open("w") as f:
        out = csv.writer(f)
        out.writerow(["frame", "interval_to_next_frames"])
        out.writerows(zip(frames[:-1], np.diff(frames)))
    with wave.open(str(path / "clock.wav")) as wav:
        decoded = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, 2)
    gaps = np.diff(frames)
    assert max(np.diff(gaps)) < 0
    assert np.abs(decoded[frames[-1]:]).max() == 0
    assert not np.array_equal(decoded[:,0], decoded[:,1])
    report = {"edge_count": count, "end_frame": int(frames[-1]), "frames": len(decoded),
              "first_gap_ms": gaps[0]*1000/sample_rate, "last_gap_ms": gaps[-1]*1000/sample_rate,
              "peak_after_stop": int(np.abs(decoded[frames[-1]:]).max())}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
