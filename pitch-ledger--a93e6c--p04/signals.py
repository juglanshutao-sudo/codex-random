"""Paired, seeded synthetic notes. WAV is signed little-endian 16-bit mono PCM."""
from dataclasses import dataclass
from pathlib import Path
import wave

import numpy as np

RATE = 16000
NOTES = (110, 146.83, 196, 293.66, 440)
TYPES = ("harmonic", "missing_f0", "weak_odd", "even_only", "snr20", "snr12", "snr6", "snr0")
DEFAULT_SEED = 8401


@dataclass(frozen=True)
class Case:
    id: str
    kind: str
    nominal: float | None
    reference: float | None
    pitch_index: int
    rep: int
    snr: int | None = None


def cases():
    for i, hz in enumerate(NOTES):
        for rep in range(3):
            for kind in TYPES:
                ref = 2 * hz if kind == "even_only" else hz
                snr = int(kind[3:]) if kind.startswith("snr") else None
                yield Case(f"{kind}-p{i+1}-r{rep+1}", kind, hz, ref, i, rep, snr)
    for rep in range(3):
        yield Case(f"noise-r{rep+1}", "noise", None, None, 5, rep)
    yield Case("silence", "silence", None, None, 6, 0)


def rms(x):
    return np.sqrt(np.mean(x * x))


def synthesize(case, seed):
    rng = np.random.Generator(np.random.PCG64([seed, case.pitch_index, case.rep]))
    t = np.arange(RATE, dtype=float) / RATE
    phase = rng.uniform(-np.pi, np.pi, 6)
    noise = rng.normal(size=len(t))
    noise -= noise.mean()
    achieved = None
    if case.kind == "silence":
        x = np.zeros_like(t)
    elif case.kind == "noise":
        x = noise / rms(noise)
    else:
        weights = np.array([1.0, 0.62, 0.40, 0.25, 0.16, 0.10])
        if case.kind == "missing_f0":
            weights[0] = 0
        elif case.kind in ("even_only", "weak_odd"):
            weights[::2] *= 0.0 if case.kind == "even_only" else 0.035
        x = sum(weight * np.sin(2 * np.pi * h * case.nominal * t + phase[h-1])
                for h, weight in enumerate(weights, start=1))
        if case.snr is not None:
            scaled_noise = noise * (rms(x) / rms(noise)) * 10**(-case.snr / 20)
            achieved = float(20 * np.log10(rms(x) / rms(scaled_noise)))
            x += scaled_noise
    # Identical gain and fade on both components. The central measurement is untouched by fade.
    peak = np.max(np.abs(x))
    if peak > 0:
        x *= 0.82 / peak
    fade = np.linspace(0, 1, 320)
    x[:320] *= fade
    x[-320:] *= fade[::-1]
    return np.rint(32767 * x).astype("<i2"), achieved


def save_wav(path, samples):
    with wave.open(str(Path(path)), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(samples.astype("<i2").tobytes())


def load_wav(path):
    with wave.open(str(Path(path)), "rb") as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
            raise ValueError("input must be 16 kHz, mono, 16-bit PCM WAV")
        samples = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
    return samples


def central(samples, size):
    if len(samples) < size:
        raise ValueError(f"need at least {size} samples")
    start = (len(samples) - size) // 2
    return samples[start:start+size].astype(float) / 32768
