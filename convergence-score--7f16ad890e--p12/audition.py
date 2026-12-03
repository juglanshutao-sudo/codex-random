"""Deterministic stereo additive audition driven by decoded MIDI notes and controls."""
import math
import wave

import numpy as np

RATE = 32000
TAIL = 0.22
PARTIALS = {
    11: [(1, 1.0), (2, 0.16), (4, 0.31), (7, 0.05)],
    6: [(1, 0.85), (2, 0.55), (3, 0.28), (4, 0.16), (6, 0.11)],
    71: [(1, 1.0), (3, 0.31), (5, 0.14), (7, 0.04)],
}


def frame_count(perf):
    return round((perf.last_tick * perf.tick_seconds + TAIL) * RATE)


def synthesize(perf, first, stop_frame, channel=None):
    """Render a sample window, keeping the original attack phase of carried notes."""
    mix = np.zeros((stop_frame - first, 2))
    for n in perf.notes:
        if channel is not None and n.channel != channel:
            continue
        start = round(n.start * perf.tick_seconds * RATE)
        stop = round(n.end * perf.tick_seconds * RATE)
        program = perf.controls[n.channel, "program"]
        pan = perf.controls[n.channel, "pan"] / 127 * math.pi / 2
        left = max(first, start)
        right = min(stop_frame, stop + round(TAIL * RATE))
        if right <= left:
            continue
        t = np.arange(left - start, right - start) / RATE
        f = 440 * 2 ** ((n.pitch - 69) / 12)
        carrier = 2 * np.pi * f * t
        if program == 71:
            carrier += 0.14 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(t * 4, 1)
        signal = np.zeros(right - left)
        for harmonic, amplitude in PARTIALS[program]:
            if harmonic * f < RATE * 0.48:
                brightness = 0 if program == 71 else (harmonic - 1) * 2.3
                signal += amplitude * np.exp(-brightness * t) * np.sin(harmonic * carrier)
        attack, decay, release = {11: (0.003, 1.7, 0.047), 6: (0.002, 2.7, 0.03),
                                  71: (0.016, 0.3, 0.028)}[program]
        held = (stop - start) / RATE
        envelope = np.minimum(1, t / attack) * np.exp(-decay * t - np.maximum(t - held, 0) / release)
        signal *= envelope * (n.velocity / 127) ** 1.5
        mix[left - first:right - first, 0] += signal * math.cos(pan)
        mix[left - first:right - first, 1] += signal * math.sin(pan)
    return mix


def write_pcm(path, mix, gain):
    pcm = np.rint(mix * gain).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes(pcm.tobytes())


def write_wav(path, perf):
    mix = synthesize(perf, 0, frame_count(perf))
    peak = float(np.abs(mix).max())
    if not peak:
        raise ValueError("silent audition")
    write_pcm(path, mix, 0.87 * 32767 / peak)
