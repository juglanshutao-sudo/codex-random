"""Sound sources and the analysis/synthesis bank. All arrays are mono float64."""
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy import ndimage, signal

RATE = 24000
FFT = 768
HOP = 192


def rms(x):
    return np.sqrt(np.mean(x * x))


def level(x, target):
    return x * (target / max(rms(x), 1e-9))


def edge_fade(x, seconds):
    count = min(round(RATE * seconds), len(x) // 2)
    if count:
        ramp = np.sin(np.linspace(0, np.pi / 2, count)) ** 2
        x[:count] *= ramp
        x[-count:] *= ramp[::-1]
    return x


def speech(words, voice, temp_root):
    with tempfile.TemporaryDirectory(dir=temp_root) as tmp:
        Path(tmp, "line.txt").write_text(words, encoding="utf-8")
        pcm = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
            f"flite=textfile=line.txt:voice={voice}", "-ar", str(RATE), "-ac",
            "1", "-f", "f32le", "-"
        ], cwd=tmp)
    raw = np.frombuffer(pcm, "<f4").astype(float)
    active = np.flatnonzero(np.abs(raw) > .003)
    if active.size == 0:
        raise ValueError("speech synthesizer returned silence")
    margin = round(.045 * RATE)
    dry = raw[max(0, active[0] - margin):active[-1] + margin + 1].copy()
    return edge_fade(level(dry - dry.mean(), .105), .012)


def carrier(kind, n, seed):
    """Three synthesized rooms, with noise sufficient to excite voiced and fricative bands."""
    rng = np.random.default_rng(seed)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    if kind == "lift":
        hz = 78 + 8 * np.sin(2 * np.pi * .13 * t) + .8 * np.sin(2 * np.pi * 3.2 * t)
        phase = np.cumsum(hz) / RATE
        teeth = sum(np.sin(2 * np.pi * h * phase) / h**.85 for h in range(1, 39))
        fabric = teeth + .22 * noise + .22 * np.sin(2 * np.pi * 49 * t)
    elif kind == "gutter":
        drops = np.zeros(n)
        taps = np.cumsum(rng.exponential(.062, int(n / RATE * 32) + 64)) * RATE
        for position in taps.astype(int):
            if position >= n:
                break
            length = min(n - position, int(.115 * RATE))
            age = t[:length]
            hz = rng.uniform(650, 3100)
            drops[position:position + length] += (rng.uniform(.55, 1.35) * np.exp(-age * 48)
                * np.sin(2 * np.pi * (hz * age - 600 * age**2)))
        fabric = drops + .26 * noise
    elif kind == "duct":
        flutter = 1 + .23 * np.sin(2 * np.pi * 6.3 * t)
        wind = signal.sosfilt(signal.butter(2, 820, fs=RATE, output="sos"), noise)
        pipes = sum(a * np.sin(2 * np.pi * h * t + .42 * np.sin(.8 * t))
                    for h, a in [(143, .23), (286, .11), (427, .055)])
        fabric = flutter * (2.3 * wind + pipes) + .17 * noise
    else:
        raise ValueError(f"unknown carrier {kind!r}")
    return level(fabric - fabric.mean(), .1)


def bank(bands):
    """Triangular filters with constant adjacent spacing on the ERB-rate scale."""
    if not isinstance(bands, (int, np.integer)) or not 4 <= bands <= 72:
        raise ValueError("band count must be an integer in 4..72")
    f = np.fft.rfftfreq(FFT, 1 / RATE)
    erb = 21.4 * np.log10(1 + .00437 * f)
    position = erb / erb[-1] * (bands - 1)
    weights = np.maximum(0, 1 - np.abs(np.arange(bands)[:, None] - position))
    if np.any(weights.sum(axis=1) == 0):
        # At fine ERB spacing an entire low-frequency triangle can fall between
        # FFT samples. Average every triangle across its FFT cell in ERB space.
        edges = np.r_[position[0], (position[:-1] + position[1:]) / 2, position[-1]]
        offset = edges - np.arange(bands)[:, None]
        rising = np.clip(offset + 1, 0, 1)
        falling = np.clip(offset, 0, 1)
        integral = .5 * rising**2 + falling - .5 * falling**2
        weights = np.diff(integral, axis=1) / np.diff(edges)
    return weights


def vocode(dry, material, bands=32):
    if len(dry) != len(material):
        raise ValueError("speech and carrier must cover equal time")
    opts = dict(fs=RATE, nperseg=FFT, noverlap=FFT-HOP, window="hann")
    _, _, d = signal.stft(dry, **opts)
    _, _, c = signal.stft(material, **opts)
    filters = bank(bands)
    mass = filters.sum(axis=1, keepdims=True)
    desired = np.sqrt((filters @ np.abs(d)**2) / mass)
    reference = np.sqrt((filters @ np.abs(c)**2) / mass)
    # A moving carrier floor preserves some drip and fan texture under speech.
    denominator = .62 * ndimage.gaussian_filter1d(reference, 2, axis=1)
    denominator += .38 * reference.mean(axis=1, keepdims=True) + 1e-5
    gains = np.minimum(desired / denominator, 28)
    _, voiced = signal.istft(c * (filters.T @ gains), **opts)
    voiced = voiced[:len(dry)]
    if rms(voiced) < 1e-9:
        return np.zeros(len(dry))
    return edge_fade(level(voiced, rms(dry)), .01)


def flac(path, audio):
    if not np.all(np.isfinite(audio)):
        raise ValueError("cannot encode non-finite audio samples")
    pcm = np.rint(np.clip(audio, -1, 32767/32768) * 32768).astype("<i2")
    channels = audio.shape[1] if audio.ndim == 2 else 1
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "s16le",
        "-ar", str(RATE), "-ac", str(channels), "-i", "-", "-map_metadata", "-1",
        "-c:a", "flac", "-compression_level", "8", str(path)], input=pcm.tobytes(), check=True)
