"""Render a selected pair in each of the three tuning methods."""
import math
import sys
import wave
from array import array


def write_demo(path, pair, scales, decay, seconds=8):
    # Choose the least of three standard sample rates that leaves a transition band.
    peak_hz = max(pair.low_hz, max(scales.values()) * pair.upper_hz)
    rate = next((r for r in (16000, 32000, 48000) if peak_hz < .46*r), None)
    if rate is None:
        raise ValueError("selected pair exceeds the demo frequency band; choose a lower pair or tone")
    low_amp, upper_amp = (2*pair.k)**(-decay), pair.k**(-decay)
    gain = .75*32767/(low_amp+upper_amp)
    frames = seconds*rate
    with wave.open(str(path), "wb") as handle:
        handle.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for index, name in enumerate(("tet", "first", "multi")):
            if index:
                handle.writeframes(b"\x00\x00" * (rate//2))
            upper = scales[name]*pair.upper_hz
            samples = array("h")
            for i in range(frames):
                t = i/rate
                fade = min(1., t/.02, (frames-1-i)/(.02*rate))
                signal = (low_amp*math.sin(math.tau*pair.low_hz*t)
                          + upper_amp*math.sin(math.tau*upper*t))
                samples.append(round(fade*gain*signal))
            if sys.byteorder != "little":
                samples.byteswap()
            handle.writeframes(samples.tobytes())
