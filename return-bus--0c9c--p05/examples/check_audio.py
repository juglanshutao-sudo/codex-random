"""Independent sample oracle for the supplied show.json."""
import argparse
import struct
import wave
from pathlib import Path

def pcm(path):
    with wave.open(str(path), "rb") as w:
        frames = list(struct.iter_unpack("<" + "h"*w.getnchannels(), w.readframes(w.getnframes())))
        return w.getframerate(), frames

def half_up(num, den):
    q, r = divmod(abs(num), den)
    return (-1 if num < 0 else 1) * (q + (r*2 >= den))

def check(source, result):
    sr, signal = pcm(source)
    for dest, other in [("london", 3), ("accra", 2)]:
        rate, got = pcm(result / ("to-" + dest + ".wav"))
        assert sr == rate and len(signal) == len(got) and len(signal) > 0
        for i, (row, out) in enumerate(zip(signal, got)):
            value = half_up(2*row[0] + row[1] + 2*row[other], 4)
            assert out == (min(32767, max(-32768, value)),), (dest, i, out, value)
        print(f"to-{dest}: {len(got)} samples matched at {rate} Hz")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("result", type=Path)
    args = p.parse_args()
    check(args.input, args.result)
