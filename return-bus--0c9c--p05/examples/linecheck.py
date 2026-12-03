"""Four isolated ID tones, followed by all four together. 3 seconds, 12 kHz."""
import argparse
import math
import struct
import wave

def generate(path):
    rate = 12000
    notes = (220, 330, 440, 550)
    with wave.open(str(path), "wb") as out:
        out.setparams((4, 2, rate, 0, "NONE", "PCM"))
        for slot in range(6):
            frames = bytearray()
            for i in range(rate//2):
                # 15 ms fades at either end of each station ID.
                env = max(0, min(1, i/180, (rate/2-1-i)/180))
                values = [round(6000*env*math.sin(2*math.pi*f*i/rate))
                          if (slot == c or slot == 5) else 0 for c,f in enumerate(notes)]
                frames.extend(struct.pack("<4h", *values))
            out.writeframes(frames)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    generate(parser.parse_args().output)
