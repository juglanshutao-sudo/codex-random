"""Build a short editorial session from the accompanying CC-BY recording."""
import argparse
from pathlib import Path
import wave
import numpy as np


def build(path):
    with wave.open(str(Path(__file__).with_name("robin.wav")), "rb") as source:
        rate = source.getframerate()
        image = np.frombuffer(source.readframes(source.getnframes()), "<i2").reshape(-1, 2)
    # Use the same real call at matching gains; change only the right-channel polarity.
    start = rate // 2
    field = image[start:start + rate].astype(np.int32)
    voice = np.rint(field.mean(axis=1)).astype("<i2")
    centered = np.column_stack((voice, voice))
    inverted = np.column_stack((voice, -voice))
    segments = [centered, field, inverted, centered]
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, rate, 4 * rate, "NONE", "not compressed"))
        for chunk in segments:
            out.writeframes(chunk.astype("<i2").tobytes())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if args.output.exists():
        cli.error("choose a new output path")
    build(args.output)
