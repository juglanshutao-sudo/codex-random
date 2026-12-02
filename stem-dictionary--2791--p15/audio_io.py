"""Shared linear-Gain mono WAV and overlap/add transforms."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile

FFT = 512
HOP = 128
WINDOW = np.hanning(FFT + 1)[:-1]


def read_wav(path, rate=None, *, require_full_scale=True):
    sr, raw = wavfile.read(path)
    if raw.ndim != 1:
        raise ValueError('mono WAV required: ' + str(path))
    if rate is not None and sr != rate:
        raise ValueError(f'sample rate mismatch: expected {rate}, found {sr}')
    if not 8000 <= sr <= 96000 or not 1 <= len(raw) <= 1_500_000:
        raise ValueError('sample rate must be 8000..96000 Hz; length 1..1500000 samples')
    if raw.dtype == np.uint8:
        y = (raw.astype(float) - 128) / 128
    elif raw.dtype.kind == 'i':
        y = raw.astype(float) / (2 ** (8 * raw.dtype.itemsize - 1))
    elif raw.dtype.kind == 'f':
        y = raw.astype(float)
    else:
        raise ValueError('unsupported WAV encoding')
    if not np.isfinite(y).all() or (require_full_scale and np.max(np.abs(y)) > 1):
        raise ValueError('WAV samples must be finite and within +/-1 full scale')
    return sr, y


def transform(y):
    pad = FFT // 2
    x = np.pad(y, (pad, pad + (-len(y)) % HOP))
    frames = np.lib.stride_tricks.sliding_window_view(x, FFT)[::HOP]
    return np.fft.rfft(frames * WINDOW, axis=1).T.copy()


def invert(spectrum, length):
    frames = np.fft.irfft(spectrum.T, n=FFT) * WINDOW
    audio = np.zeros(HOP * (len(frames)-1) + FFT)
    gain = np.zeros_like(audio)
    for i, frame in enumerate(frames):
        section = slice(i * HOP, i * HOP + FFT)
        audio[section] += frame
        gain[section] += WINDOW ** 2
    take = slice(FFT // 2, FFT // 2 + length)
    return audio[take] / gain[take]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
