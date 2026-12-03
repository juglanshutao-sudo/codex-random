"""Mono mallets, independent stereo early arrivals and a seeded diffuse field."""
import json
from pathlib import Path

import numpy as np

RATE = 32000
ROOT = Path(__file__).resolve().parent


def spaces():
    return json.loads((ROOT / "spaces.json").read_text())


def impulse(room):
    """Tap amplitudes are linear. Late tail_energy is an L2 norm per ear."""
    offset = round(RATE * room["late_ms"] / 1000)
    count = round(RATE * room["rt60_s"] * 1.45)
    time = np.arange(count) / RATE
    envelope = np.minimum(time / 0.025, 1) * 10 ** (-3 * time / room["rt60_s"])
    rng = np.random.default_rng(room["seed"])
    output = np.zeros((offset + count, 2))
    for ch, side in enumerate("LR"):
        for delay, weight in room["taps_ms_" + side]:
            output[round(RATE * delay / 1000), ch] += weight
        # A decaying low-pass FIR colors the diffuse part without touching the taps.
        colored = np.convolve(rng.normal(size=count), room["color"] ** np.arange(48))[:count]
        tail = colored * envelope
        output[offset:, ch] = tail * room["tail_energy"] / np.linalg.norm(tail)
    return output


def resonance(room, frames):
    """Delayed pressure modes, driven by the same strike as the discrete reflections."""
    response = np.zeros((frames, 2))
    for mode in room.get("modal_returns", []):
        hz, tau = mode["hz"], mode["decay_s"]
        start = round(mode["onset_ms"] * RATE / 1000)
        if not (0 < hz < RATE / 2 and tau > 0 and 0 <= start < frames):
            raise ValueError("invalid modal return frequency, decay or onset")
        time = np.arange(frames - start) / RATE
        # Scale so the gain near resonance does not grow when decay is lengthened.
        ring = (2 / (RATE * tau) * np.sin(2 * np.pi * hz * time)
                * np.exp(-time / tau))
        fade = min(len(ring), round(.025 * RATE))
        ring[-fade:] *= np.linspace(1, 0, fade)
        response[start:] += ring[:, None] * mode["gain_LR"]
    return response


def strike(note, timbre):
    """Three tools: hardwood, brass latch, glazed lip. Modal pairs model beating."""
    f0 = 440 * 2 ** ((note - 69) / 12)
    modes = {
        "wood": [(1, 1, .105), (2.71, .49, .048), (4.38, .26, .029)],
        "brass": [(1, .72, .29), (1.008, .21, .235), (2.54, .48, .14), (4.11, .22, .095)],
        "clay": [(1, .93, .19), (1.49, .33, .145), (3.82, .29, .073)],
    }[timbre]
    time = np.arange(round(RATE * 8 * max(m[2] for m in modes))) / RATE
    body = np.zeros(len(time))
    for ratio, gain, decay in modes:
        body += gain * np.sin(2*np.pi*f0*ratio*time) * np.exp(-time / decay)
    rng = np.random.default_rng(1107 + int(note))
    grain = rng.normal(size=len(time)) * np.exp(-time / .0032)
    body = (body + .32 * grain) * (1 - np.exp(-time / .0009))
    body[-640:] *= np.linspace(1, 0, 640)
    return body / max(abs(body))


def project(source, ir):
    n = len(source) + len(ir) - 1
    fft_size = 1 << (n - 1).bit_length()
    source_spectrum = np.fft.rfft(source, fft_size)[:, None]
    field = np.fft.rfft(ir, fft_size, axis=0)
    return np.fft.irfft(source_spectrum * field, fft_size, axis=0)[:n]
