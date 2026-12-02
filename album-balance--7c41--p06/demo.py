"""Write a short original stereo two-movement suite under a new directory."""
import argparse
import math
from pathlib import Path
import struct
import wave


def score(folder):
    folder.mkdir()
    parts = [("01-felt", [55, 62, 67, 69, 65, 62, 60, 67], .18),
             ("02-glass", [74, 72, 67, 70, 65, 67, 62, 55], .045)]
    rate = 44100
    for title, notes, amplitude in parts:
        with wave.open(str(folder / (title + ".wav")), "wb") as stream:
            stream.setparams((2, 2, rate, 0, "NONE", "not compressed"))
            for k, note in enumerate(notes):
                freq = 440 * 2 ** ((note - 69) / 12)
                block = bytearray()
                for i in range(rate // 4):
                    t = i / rate
                    env = min(1, t * 120, (.25 - t) * 80) * math.exp(-7*t)
                    phase = math.tau * freq * t
                    left = math.sin(phase) + .24 * math.sin(phase * 2.003)
                    right = math.sin(phase) + .24 * math.sin(phase * 3.002)
                    scale = 29000 * amplitude * env
                    block.extend(struct.pack("<hh", round(scale * left), round(scale * right)))
                stream.writeframes(block)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_directory", type=Path)
    score(p.parse_args().new_directory)
