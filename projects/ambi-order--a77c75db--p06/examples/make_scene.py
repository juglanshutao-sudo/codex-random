"""Create a 3-second 24-bit FuMa spatial line check (front, left, up)."""
import argparse
import math
from pathlib import Path
import wave


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new .wav path")
    path = parser.parse_args().destination
    rate = 12000
    with path.open("xb") as file, wave.open(file, "wb") as out:
        out.setparams((4, 3, rate, 3 * rate, "NONE", ""))
        for direction, frequency in enumerate((220, 330, 440)):
            data = bytearray()
            for i in range(rate):
                # A short fade at both edges prevents steps between the three notes.
                fade = min(1, i / (rate * 0.05), (rate - i - 1) / (rate * 0.05))
                tone = round(2500000 * fade * math.sin(2 * math.pi * frequency * i / rate))
                frame = [round(tone / math.sqrt(2)), 0, 0, 0]
                frame[direction + 1] = tone
                for value in frame:
                    data.extend(value.to_bytes(3, "little", signed=True))
            out.writeframesraw(data)


if __name__ == "__main__":
    main()
