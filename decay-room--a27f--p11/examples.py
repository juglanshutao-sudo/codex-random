"""Author-generated, deterministic PCM fixtures. Each time is in seconds."""
import argparse
import math
import random
import wave
from pathlib import Path


def response(rt60=.6, duration=1.2, rate=8000, gain=.7, noise=0, seed=11, second=None):
    rng = random.Random(seed)
    for i in range(round(rate * duration)):
        t = i / rate
        # Pressure slope is -3 decades per RT60. Random signs leave energy exact.
        decades = t / rt60
        if second and t >= second[0]:
            decades = second[0] / rt60 + (t - second[0]) / second[1]
        carrier = (1 if rng.getrandbits(1) else -1) * 10 ** (-3 * decades)
        yield gain * (carrier + rng.uniform(-noise, noise))


def write_wav(path, channels, rate=8000, width=3):
    scale = 1 << (width * 8 - 1)
    payload = bytearray()
    for frame in zip(*channels, strict=True):
        for value in frame:
            code = max(-scale, min(scale-1, round(value*scale)))
            payload.extend((code if width > 1 else code + 128).to_bytes(
                width, 'little', signed=width > 1))
    with wave.open(str(path), 'wb') as stream:
        stream.setparams((len(channels), width, rate, 0, 'NONE', 'not compressed'))
        stream.writeframes(payload)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path, nargs='?', default=Path('examples'))
    directory = p.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    write_wav(directory/'reference.wav', [response()])
    write_wav(directory/'noisy.wav', [response(noise=.014)])
    write_wav(directory/'short.wav', [response(duration=.12)])
    write_wav(directory/'two-stage.wav', [response(rt60=.35, second=(.10, .85))])


if __name__ == '__main__':
    main()
