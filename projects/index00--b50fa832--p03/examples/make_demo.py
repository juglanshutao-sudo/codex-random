"""Generate a compact, original stereo sound-check and alternative physical layouts."""
import argparse
import math
import struct
import wave
from pathlib import Path

S = 588


def write(path, data):
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
        f.writeframes(data)


def signal(length, left, right, volume):
    data = bytearray()
    for i in range(length):
        env = min(1, i/400, (length-i)/550)
        vals = [round(volume*env*(math.sin(2*math.pi*f*i/44100) +
                                  .2*math.sin(2*math.pi*2*f*i/44100))) for f in (left,right)]
        data.extend(struct.pack("<hh", *vals))
    return data


def make(root):
    root.mkdir(parents=True, exist_ok=True)
    # Disk image included in the distribution can be used without generating anything.
    intro = signal(40*S, 330, 495, 5500)
    count = signal(9*S, 880, 660, 3300)
    end = signal(56*S+13, 392, 588, 5500)
    write(root/"sound-check.wav", intro + count + end)
    write(root/"side A.wav", intro + count)
    write(root/"side B.wav", end)
    (root/"image.cue").write_text('''TITLE "Sound check"
FILE "sound-check.wav" WAVE
  TRACK 01 AUDIO
    TITLE "Opening dyad"
    INDEX 01 00:00:00
  TRACK 02 AUDIO
    TITLE "Closing dyad"
    INDEX 00 00:00:40
    INDEX 01 00:00:49
''', encoding="utf-8")
    (root/"split.cue").write_text('''FILE "side A.wav" WAVE
  TRACK 01 AUDIO
    INDEX 01 00:00:00
  TRACK 02 AUDIO
    INDEX 00 00:00:40
FILE "side B.wav" WAVE
    INDEX 01 00:00:00
''', encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    make(p.parse_args().directory)
