"""Write the original 2.4 s 'Brass Ruler' study: three modeled strikes and a scrape."""
from array import array
import math
from pathlib import Path
import random
import sys
import wave


def main():
    rng = random.Random(2071)
    sr = 22050
    signal = array("h")
    prev_noise = 0
    for i in range(round(2.4 * sr)):
        t = i / sr
        value = 0
        noise = rng.uniform(-1, 1)
        for onset, fundamental, strength in ((0.02, 196, 0.9), (0.61, 293.66, 0.75),
                                              (1.43, 246.94, 0.8), (1.92, 392, 0.6)):
            age = t - onset
            if age < 0:
                continue
            for multiple, gain, decay in ((1, .53, 5), (2.72, .24, 11), (5.41, .13, 25)):
                value += strength * gain * math.exp(-age*decay) * math.sin(math.tau*fundamental*multiple*age)
            value += .10 * strength * math.exp(-age*150) * noise
        if 0.96 < t < 1.38:
            scrape = math.sin(math.pi * (t-.96)/.42) ** 2
            value += .16 * scrape * (noise-prev_noise) * (0.6 + 0.4*math.sin(t*math.tau*31))
        prev_noise = noise
        value *= min(1, (2.4 - t) / .04)
        signal.append(round(30000 * value))
    if sys.byteorder != "little":
        signal.byteswap()
    with wave.open(str(Path(__file__).with_name("ruler.wav")), "wb") as out:
        out.setparams((1, 2, sr, len(signal), "NONE", "not compressed"))
        out.writeframes(signal.tobytes())


if __name__ == "__main__":
    main()
