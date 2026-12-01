"""Fixed-voice, phase-shifted band-limited saw with a spectral Butterworth magnitude."""
from functools import lru_cache
import json
from pathlib import Path
import wave

import numpy as np

RATE = 12000
GATE = 0.4
T = np.arange(round(RATE * 0.8)) / RATE
NOTES = np.arange(48, 73)
KEYS = ('attack_ms', 'release_ms', 'cutoff_hz')
LOW = np.array([10., 35., 240.])
HIGH = np.array([155., 350., 2150.])


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def freq(note):
    return 440. * 2. ** ((note - 69) / 12.)


@lru_cache(32)
def oscillators(note):
    h = np.arange(1, 13)
    h = h[h * freq(note) < RATE * 0.48]
    angle = 2 * np.pi * freq(note) * h[:, None] * T
    return h, np.sin(angle), np.cos(angle)


def render(params, note, gain=0.6, phase=0.):
    attack_ms, release_ms, cutoff = params
    h, sin_bank, cos_bank = oscillators(note)
    weights = 1 / (h * np.sqrt(1 + (h * freq(note) / cutoff) ** 8))
    # Reduce before multiplying so very large finite phases stay renderable.
    phase = phase % (2 * np.pi)
    angle = h * phase
    signal = (weights * np.cos(angle)) @ sin_bank + (weights * np.sin(angle)) @ cos_bank
    envelope = np.minimum(np.minimum(T / (attack_ms * 0.001), 1.),
                          np.maximum(1 - (T - GATE) / (release_ms * 0.001), 0.))
    signal *= envelope
    return signal * (gain / max(abs(signal)))


def samples(x):
    return np.round(np.clip(x, -1, 1) * 32767).astype('<i2')


def write_wav(path, x):
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(samples(x).tobytes())


def read_wav(path):
    with wave.open(str(path), 'rb') as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, RATE):
            raise ValueError('Expected mono PCM16 at 12000 Hz.')
        if wav.getnframes() != len(T):
            raise ValueError('Expected 0.800 seconds (9600 samples), including release/padding.')
        x = np.frombuffer(wav.readframes(len(T)), dtype='<i2').astype(float) / 32767.
    if len(x) != len(T):
        raise ValueError('WAV sample payload is truncated.')
    return x
