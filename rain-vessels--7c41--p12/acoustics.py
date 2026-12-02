"""Short near-field impact responses. All time constants are artistic settings."""
import wave

import numpy as np

TAU = 2 * np.pi


def parameters(vessel, level, volume, contact):
    rim = contact < 0.91 - 0.77 * level
    return {
        "contact": "wall" if rim else "water",
        "ring_hz": vessel["modes_hz"][0] * (1 - 0.17 * level),
        "decay_s": vessel["ring_s"] * (1 - 0.73 * level),
        "bubble_hz": vessel["bubble_hz"] * (0.79 + 0.51 * level) / volume ** 0.34,
    }


def voice(vessel, level, volume, contact, grain_seed, rate, solo=None):
    """Generate one mono drop; rate and stochastic microstructure are explicit."""
    p = parameters(vessel, level, volume, contact)
    rng = np.random.default_rng(grain_seed)
    rim = p["contact"] == "wall"
    duration = max(0.26, min(1.8, 8.0 * p["decay_s"]))
    t = np.arange(int(np.ceil(duration * rate))) / rate
    strength = volume ** 0.64
    ring = np.zeros_like(t)
    for index, (frequency, weight) in enumerate(zip(vessel["modes_hz"], vessel["weights"])):
        hz = frequency * p["ring_hz"] / vessel["modes_hz"][0]
        phase = rng.uniform(-0.27, 0.27)
        ring += weight * np.sin(TAU * hz * t + phase) * np.exp(-t * (1 + 0.38 * index) / p["decay_s"])
    ring *= (0.22 if rim else 0.039) * (1 - 0.32 * level)
    ring *= -np.expm1(-t / 0.0008)
    # A contracting bubble sweeps upward, followed by a weaker satellite bubble.
    bubble = np.zeros_like(t)
    for delay, ratio, amplitude in [(0.002, 1, 1), (0.013, 1.52, 0.27)]:
        u = np.maximum(0, t - delay)
        glide = u + 0.28 * 0.012 * np.expm1(-u / 0.012)
        bubble += amplitude * np.sin(TAU * p["bubble_hz"] * ratio * glide) * (-np.expm1(-u / 0.0014)) * np.exp(-u / (0.017 + 0.024 * level))
    bubble *= (0.087 if rim else 0.36) * (0.67 + 0.54 * level)
    noise = rng.normal(size=len(t))
    hiss = (noise - np.roll(noise, 1)) * np.exp(-t / (0.004 if rim else 0.011))
    hiss *= (0.035 if rim else 0.060) * (-np.expm1(-t / 0.00055))
    if solo is None:
        result = ring + bubble + hiss
    else:
        result = {"ring": ring, "bubble": bubble, "spray": hiss}[solo]
    # Remove any step at the end of the finite render window.
    return strength * result * np.minimum(1.0, (duration - t) / 0.009)


def save_wav(path, data, rate):
    data = np.array(data)
    with wave.open(str(path), "wb") as out:
        out.setparams((1 if data.ndim == 1 else data.shape[1], 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(np.rint(np.clip(data, -1, 1) * 32767).astype("<i2").tobytes())
