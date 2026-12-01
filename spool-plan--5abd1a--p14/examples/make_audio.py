"""Render an original four-note cue study; no external assets."""
from array import array
from math import exp, pi, sin
from pathlib import Path
import sys
import wave


def render(path):
    rate = 24000
    notes = [(0, 174.61), (1.001, 261.63), (1.665, 311.13), (2.667, 349.23)]
    samples = array("h")
    for frame in range(83171):
        t = frame / rate
        value = 0
        for onset, pitch in notes:
            age = t - onset
            if age >= 0:
                value += min(age / .012, 1) * exp(-5 * age) * (
                    sin(2 * pi * pitch * age) + .22 * sin(6 * pi * pitch * age))
        samples.append(int(8500 * value))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(samples.tobytes())


if __name__ == "__main__":
    render(Path(__file__).with_name("four-cues.wav"))
