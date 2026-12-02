"""Small supervised spectral dictionary separator. Arrays use samples × channels."""
import json
import os
import re
import tempfile
import struct
import warnings
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.io import wavfile

EPS = 1e-12
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}\Z")


def read_wav(path):
    path = Path(path)
    try:
        with warnings.catch_warnings():
            # scipy can otherwise return a shorter, apparently valid recording.
            warnings.filterwarnings("error", message=".*(EOF|incomplete|truncated).*",
                                    category=wavfile.WavFileWarning)
            rate, raw = wavfile.read(path)
    except (OSError, ValueError, EOFError, struct.error, wavfile.WavFileWarning) as exc:
        raise ValueError(f"Cannot read WAV {path}: {exc}") from exc
    if not 8000 <= rate <= 192000 or raw.ndim not in (1, 2) or not len(raw):
        raise ValueError(f"{path}: expected a nonempty 8–192 kHz mono or stereo WAV")
    if raw.ndim == 2 and raw.shape[1] not in (1, 2):
        raise ValueError(f"{path}: only mono and stereo WAVs are supported")
    if raw.dtype.kind == "i":
        data = raw.astype(np.float64) / (2 ** (raw.dtype.itemsize * 8 - 1))
    elif raw.dtype == np.uint8:
        data = (raw.astype(np.float64) - 128) / 128
    elif raw.dtype.kind == "f":
        data = raw.astype(np.float64)
    else:
        raise ValueError(f"{path}: unsupported WAV encoding {raw.dtype}")
    if not np.isfinite(data).all():
        raise ValueError(f"{path}: contains non-finite audio samples")
    return int(rate), data.reshape(len(data), -1)


def write_pcm(path, rate, data):
    pcm = np.clip(np.rint(data * 32768), -32768, 32767).astype(np.int16)
    wavfile.write(path, rate, pcm)


def window(size):
    return np.sin(np.pi * (np.arange(size) + 0.5) / size)


def frames(samples, size):
    hop = size // 4
    left = size // 2
    right = left + (-len(samples)) % hop
    padded = np.pad(samples, ((left, right), (0, 0)))
    return np.lib.stride_tricks.sliding_window_view(padded, size, axis=0)[::hop]


def spectrum(batch, win):
    # frame × channel × bin
    return np.fft.rfft(batch * win, axis=-1)


def magnitude(spec):
    return np.sqrt(np.mean(np.abs(spec) ** 2, axis=1)).T


def product(left, right):
    # Small inner dimensions are typical; avoid a multithreaded BLAS launch per update.
    return np.einsum("ik,kj->ij", left, right, optimize=False)


def active_frames(samples, size, limit=512):
    view = frames(samples, size)
    win = window(size)
    energies = np.einsum("tcn,tcn->t", view, view)
    active = np.flatnonzero(energies > max(energies.max() * 1e-5, 1e-16))
    if not len(active):
        return None
    chosen = active[np.linspace(0, len(active) - 1, min(limit, len(active)), dtype=int)]
    values = magnitude(spectrum(view[chosen], win))
    return values / np.maximum(np.linalg.norm(values, axis=0), EPS)


def learn(values, rank):
    if values.shape[1] < rank:
        raise ValueError(f"Need at least {rank} active frames; add more solo examples")
    # Start on real spectra. Farthest-first selects different attack/decay shapes.
    indices = [int(np.argmax(values.sum(axis=0)))]
    nearest = np.zeros(values.shape[1])
    for _ in range(1, rank):
        cosine = product(values[:, indices[-1], None].T, values)[0]
        nearest = np.maximum(nearest, cosine)
        nearest[indices] = np.inf
        indices.append(int(np.argmin(nearest)))
    basis = np.maximum(values[:, indices].copy(), 1e-7)
    activation = np.maximum(product(basis.T, values), 1e-6)
    for _ in range(50):
        activation *= product(basis.T, values) / np.maximum(product(product(basis.T, basis), activation), EPS)
        basis *= product(values, activation.T) / np.maximum(product(basis, product(activation, activation.T)), EPS)
        norms = np.maximum(np.linalg.norm(basis, axis=0), EPS)
        basis /= norms
        activation *= norms[:, None]
    return basis


@dataclass
class Model:
    rate: int
    size: int
    rank: int
    labels: list
    basis: np.ndarray

    def metadata(self):
        return dict(version=1, sample_rate=self.rate, fft_size=self.size,
                    templates_per_label=self.rank, labels=self.labels)


def check_labels(labels):
    if (not isinstance(labels, list) or not 2 <= len(labels) <= 32 or
            not all(isinstance(s, str) and LABEL.fullmatch(s) for s in labels) or
            len(set(s.lower() for s in labels)) != len(labels)):
        raise ValueError("Use 2–32 distinct labels of ASCII letters, digits, hyphens or underscores")


def fit(directory, rank=3):
    if not 1 <= rank <= 12:
        raise ValueError("templates per label must be 1–12")
    folders = sorted(p for p in Path(directory).iterdir() if p.is_dir() and not p.name.startswith("."))
    labels = [p.name for p in folders]
    check_labels(labels)
    columns = []
    rate = None
    for folder in folders:
        pieces = []
        clips = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".wav")
        if not clips:
            raise ValueError(f"No solo WAVs in {folder}")
        for clip in clips:
            sr, samples = read_wav(clip)
            if rate is None:
                rate = sr
            if sr != rate:
                raise ValueError(f"{clip}: expected {rate} Hz, found {sr} Hz")
            size = 2 ** round(np.log2(rate * .032))
            active = active_frames(samples, size)
            if active is None:
                raise ValueError(f"{clip}: training example is silent")
            pieces.append(active)
        values = np.concatenate(pieces, axis=1)
        if values.shape[1] > 2048:
            values = values[:, np.linspace(0, values.shape[1] - 1, 2048, dtype=int)]
        columns.append(learn(values, rank))
    return Model(rate, size, rank, labels, np.concatenate(columns, axis=1))


def save_model(path, model):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
    try:
        with tmp.open("wb") as f:
            np.savez_compressed(f, metadata=json.dumps(model.metadata()), basis=model.basis)
        os.link(tmp, path)  # exclusive publication; an existing model survives a failed retry
    finally:
        tmp.unlink(missing_ok=True)


def load_model(path):
    try:
        with np.load(path, allow_pickle=False) as saved:
            meta = json.loads(str(saved["metadata"].item()))
            if meta["version"] != 1:
                raise ValueError("unsupported model version")
            labels = meta["labels"]
            check_labels(labels)
            rate, size, rank = (meta[key] for key in ("sample_rate", "fft_size", "templates_per_label"))
            if not all(type(value) is int for value in (rate, size, rank)):
                raise ValueError("invalid numeric model settings")
            if not (8000 <= rate <= 192000 and size == 2 ** round(np.log2(rate * .032)) and 1 <= rank <= 12):
                raise ValueError("invalid model dimensions")
            basis = saved["basis"]
            if (basis.dtype.kind != "f" or basis.shape != (size // 2 + 1, len(labels) * rank) or
                    not np.isfinite(basis).all() or np.any(basis < 0) or np.any(basis.sum(axis=0) <= 0)):
                raise ValueError("invalid spectral dictionary")
            return Model(rate, size, rank, labels, basis)
    except (ValueError, KeyError, TypeError, EOFError, OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Invalid model {path}: {exc}") from exc


def separate(model, samples, steps=60):
    if not 1 <= steps <= 1000:
        raise ValueError("inference iterations must be 1–1000")
    size, basis = model.size, model.basis
    hop = size // 4
    win = window(size)
    view = frames(samples, size)
    padded_length = size + (len(view) - 1) * hop
    out = np.zeros((len(model.labels), padded_length, samples.shape[1]))
    norm = np.zeros(padded_length)
    gram = product(basis.T, basis)
    error_energy = input_energy = 0.
    for start in range(0, len(view), 192):
        spec = spectrum(view[start:start + 192], win)
        target = magnitude(spec)
        projection = product(basis.T, target)
        activation = np.maximum(projection, EPS)
        for _ in range(steps):
            activation *= projection / np.maximum(product(gram, activation), EPS)
        estimates = []
        for i in range(len(model.labels)):
            idx = slice(i * model.rank, (i + 1) * model.rank)
            estimates.append(product(basis[:, idx], activation[idx]))
        estimates = np.stack(estimates)
        error_energy += np.sum((estimates.sum(axis=0) - target) ** 2)
        input_energy += np.sum(target ** 2)
        powers = estimates ** 2
        total = powers.sum(axis=0)
        masks = np.divide(powers, total, out=np.full_like(powers, 1 / len(powers)), where=total > 1e-30)
        for i, mask in enumerate(masks):
            reconstructed = np.fft.irfft(spec * mask.T[:, None, :], n=size, axis=-1) * win
            for j, frame in enumerate(reconstructed):
                pos = (start + j) * hop
                out[i, pos:pos + size] += frame.T
        for j in range(len(spec)):
            pos = (start + j) * hop
            norm[pos:pos + size] += win ** 2
    keep = slice(size // 2, size // 2 + len(samples))
    out = out[:, keep] / norm[None, keep, None]
    return out, float(np.sqrt(error_energy / max(input_energy, EPS)))


@contextmanager
def staged_directory(destination):
    """Build privately beside the destination, publish only after a successful run."""
    path = Path(destination)
    if os.path.lexists(path):
        raise ValueError(f"Output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        folder = Path(staging) / "complete"
        folder.mkdir()
        yield folder
        if os.path.lexists(path):
            raise ValueError(f"Output already exists: {path}")
        folder.rename(path)


def export(model, mix, directory, steps=60):
    rate, samples = read_wav(mix)
    if rate != model.rate:
        raise ValueError(f"{mix}: model expects {model.rate} Hz, found {rate} Hz")
    with staged_directory(directory) as folder:
        estimates, error = separate(model, samples, steps)
        gain = min(1., (32767 / 32768) / max(np.max(np.abs(estimates)), EPS))
        summed = np.zeros_like(samples)
        for label, signal in zip(model.labels, estimates):
            filename = folder / (label + ".wav")
            write_pcm(filename, rate, signal * gain)
            summed += read_wav(filename)[1]
        report = dict(labels=model.labels, sample_rate=rate, frames=len(samples),
                      channels=samples.shape[1], iterations=steps, common_output_gain=float(gain),
                      magnitude_fit_relative_error=error,
                      pcm_sum_peak_error=float(np.abs(summed / gain - samples).max()))
        (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
