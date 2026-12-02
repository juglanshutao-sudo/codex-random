"""Compose the dry source for The Thaw Index using struck inharmonic modes and bowed tones."""
from pathlib import Path
import sys
import wave

import numpy as np


def compose(rate=22050):
    t = np.arange(rate*5) / rate
    rng = np.random.default_rng(1719)
    mix = np.zeros_like(t)

    # A low struck metal plate, followed by two higher strikes with shorter decay.
    for onset, fundamental, level in [(0.12, 146.83, .25), (.86, 219.1, .12), (1.48, 329.8, .1)]:
        age = np.maximum(0, t-onset)
        hit = (1-np.exp(-age/.0015))*np.exp(-age/.75)
        for ratio, weight, decay in [(1, 1, 2), (2.002, .46, .7), (2.714, .33, .4), (4.18, .25, .25)]:
            mix += level*weight*hit*np.exp(-age/decay)*np.sin(2*np.pi*fundamental*ratio*age)

    # Ribbon of bowed tones under the strikes; slightly different envelopes uncover different notes.
    for onset, length, freq, weight in [(0.52, 3.9, 196.5, .145), (1.13, 3.42, 246.7, .14),
                                          (1.86, 2.79, 369.3, .105), (2.53, 2.41, 493.9, .09)]:
        age = t-onset
        env = np.sin(np.pi*np.clip(age/length, 0, 1))**1.3
        phase = 2*np.pi*freq*age + .17*np.sin(2*np.pi*(4.2+weight)*age)
        mix += weight*env*(np.sin(phase)+.25*np.sin(2*phase)+.13*np.sin(3*phase))

    # A 73 ms brush of differentiated noise leaves an identifiable brittle event.
    age = np.maximum(t-3.62, 0)
    noise = np.diff(rng.standard_normal(len(t)+1))
    mix += .035*noise*(1-np.exp(-age/.001))*np.exp(-age/.021)
    mix *= np.clip((5-t)/.12, 0, 1)
    return mix


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("plate.wav")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        out.writeframes(np.rint(compose()*32768).astype("<i2").tobytes())
