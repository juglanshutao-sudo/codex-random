"""Reopen both bundled WAV previews and measure the second chord's bass."""
from array import array
from math import pi, sin, cos, sqrt, hypot
from pathlib import Path
import sys
import wave


def samples(path):
    with wave.open(str(path)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 16000)
        data = array("h", wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        data.byteswap()
    return data


def energy(segment, freq, sample_rate):
    step = 2*pi*freq/sample_rate
    return 2*hypot(sum(x*cos(step*i) for i,x in enumerate(segment)),
                   sum(x*sin(step*i) for i,x in enumerate(segment))) / len(segment)


def main():
    values = []
    files = ["arc", "second-bass"]
    for version in files:
        x = samples(Path("examples") / version / "listen.wav")
        segment = x[round(.77*16000):round(1.03*16000)]
        amplitude = energy(segment, 82.4069, 16000)
        print(f"{version} frames={len(x)} seconds={len(x)/16000:.5f} "
              f"peak={max(map(abs,x))} rms={sqrt(sum(n*n for n in x)/len(x)):.1f} "
              f"chord2_E2_amplitude={amplitude:.1f}")
        values.append((x, amplitude))
    a, b = values[0][0], values[1][0]
    split = round(60/84*16000)
    assert len(a) == len(b) == round(9 * 714286 / 1e6 * 16000)
    assert a[:split] == b[:split] and a[split:] != b[split:]
    assert values[0][1] > 5 * values[1][1]
    print(f"First event matches sample for sample through frame {split-1}. "
          "The second event contains a measurably stronger E2 in the default route.")


if __name__ == "__main__":
    main()
