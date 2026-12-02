"""Original monophonic test instrument. Sample-accurate ground truth in frame units."""
import wave

import numpy as np

RATE = 8000
HOP = 160
LABELS = ("_", "C", "D", "E", "G", "A")
PITCH = np.array([261.626, 293.665, 329.628, 391.995, 440.])


def synthesize(tokens, seed, *, cents=25, noise=.045):
    """Each note has an independently jittered pitch, release, and intervening rest."""
    if not tokens or any(note not in LABELS[1:] for note in tokens):
        raise ValueError("score needs one or more notes from C D E G A")
    rng = np.random.default_rng(seed)
    chunks = []
    truth = []
    def append_rest(frames):
        chunks.append(rng.normal(0, noise, frames * HOP))
        truth.extend([0] * frames)
    append_rest(3)
    for note in tokens:
        idx = LABELS.index(note)
        frames = int(rng.integers(6, 16))
        t = np.arange(frames * HOP) / RATE
        pitch = PITCH[idx - 1] * 2 ** (rng.uniform(-cents, cents) / 1200)
        phase = 2 * np.pi * pitch * t
        gain = rng.uniform(.28, .72)
        timbre = rng.uniform(.05, .38)
        attack = np.minimum(1, t / .014)
        release = np.minimum(1, (t[-1] - t) / .025)
        tone = np.sin(phase) + timbre * np.sin(2 * phase + .7) + .1 * np.sin(3 * phase)
        chunks.append(gain * attack * release * tone + rng.normal(0, noise, t.size))
        truth.extend([idx] * frames)
        append_rest(int(rng.integers(2, 7)))
    return np.clip(np.concatenate(chunks), -1, 1), np.array(truth)


def write_wave(path, signal):
    target = path if hasattr(path, "write") else str(path)
    with wave.open(target, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(np.rint(np.clip(signal, -1, 1) * 32767).astype("<i2").tobytes())


def read_wave(path):
    with wave.open(str(path), "rb") as src:
        if (src.getnchannels(), src.getsampwidth(), src.getframerate(), src.getcomptype()) != (1, 2, RATE, "NONE"):
            raise ValueError("expected mono 16-bit PCM at 8000 Hz")
        count = src.getnframes()
        if count == 0 or count > 120 * RATE:
            raise ValueError("expected a nonempty recording up to 120 seconds")
        raw = src.readframes(count)
        if len(raw) != count * 2:
            raise ValueError("truncated PCM payload")
        return np.frombuffer(raw, "<i2").astype(float) / 32768


def features(signal):
    """Forty-ms Hann spectra centered in 20-ms label frames, sampled in pitch bands."""
    samples = np.asarray(signal, dtype=float)
    if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
        raise ValueError("expected finite mono samples")
    count = (samples.size + HOP - 1) // HOP
    padded = np.pad(samples, (HOP // 2, count * HOP - samples.size + HOP // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, 2 * HOP)[::HOP]
    spectra = np.abs(np.fft.rfft(frames * np.hanning(2 * HOP), n=1024))
    bins = np.arange(spectra.shape[1]) * RATE / 1024
    channels = []
    for harmonic in (1, 2):
        for f in PITCH * harmonic:
            mask = np.abs(bins - f) <= max(12, f * .035)
            channels.append(np.log1p(np.max(spectra[:, mask], axis=1)))
    channels.append(np.log1p(100 * np.sqrt(np.mean(frames ** 2, axis=1))))
    return np.column_stack(channels)


class FrameModel:
    """Gaussian discriminant with shared shrinkage covariance, balanced class priors."""
    def __init__(self, means, precision, distance_limits):
        self.means = np.asarray(means)
        self.precision = np.asarray(precision)
        self.distance_limits = np.asarray(distance_limits)

    @classmethod
    def fit(cls, x, y):
        if set(np.unique(y)) != set(range(len(LABELS))):
            raise ValueError("training set needs every class; try more phrases")
        means = np.stack([x[y == k].mean(axis=0) for k in range(len(LABELS))])
        residuals = x - means[y]
        covariance = residuals.T @ residuals / len(x)
        diag = np.diag(np.maximum(np.diag(covariance), .001))
        precision = np.linalg.inv(.85 * covariance + .15 * diag)
        distances = np.einsum("ti,ij,tj->t", residuals, precision, residuals)
        limits = [np.quantile(distances[y == k], .995) for k in range(len(LABELS))]
        return cls(means, precision, limits)

    def distances(self, x):
        delta = x[:, None, :] - self.means
        return np.einsum("tki,ij,tkj->tk", delta, self.precision, delta)

    def posteriors(self, x):
        logits = -.5 * self.distances(x)
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        return probs / probs.sum(axis=1, keepdims=True)


def train(seed=18371, n=48):
    """Draw training phrases from an explicit seed stream, separate from test seeds."""
    rng = np.random.default_rng(seed)
    xs, ys = [], []
    for _ in range(n):
        notes = rng.choice(LABELS[1:], size=8)
        audio, truth = synthesize(list(notes), int(rng.integers(2**32)), cents=35)
        xs.append(features(audio))
        ys.append(truth)
    return FrameModel.fit(np.vstack(xs), np.concatenate(ys))
