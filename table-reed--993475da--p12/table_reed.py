#!/usr/bin/env python3
"""Edit additive voices in JSON, bake cycle banks, recover spectra and audition scans."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import warnings
import wave

import numpy as np
from scipy.io import wavfile
from scipy.io.wavfile import WavFileWarning

PCM = 2**23
MAX_FRAMES = 256
MAX_SIZE = 4096
MAX_INPUT_SIZE = 16384


def bounded(value, title, minimum, maximum, integer=False):
    kinds = (int,) if integer else (int, float)
    if type(value) not in kinds or not minimum <= value <= maximum:
        raise ValueError(f"{title} must be {'an integer' if integer else 'a number'} from {minimum} to {maximum}")
    return value


def frame_size(value):
    bounded(value, "cycle size", 64, MAX_SIZE, integer=True)
    if value & (value - 1):
        raise ValueError("cycle size must be a power of two")
    return value


def label(value, title):
    if not isinstance(value, str) or not value.strip() or len(value) > 120:
        raise ValueError(f"{title} must be 1–120 characters")
    return value


def record(value, title, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys():
        raise ValueError(f"{title} needs fields {', '.join(required)}")
    extra = value.keys() - set(required) - set(optional)
    if extra:
        raise ValueError(f"unknown {title} field {sorted(extra)[0]!r}")


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def load(path):
    if path.stat().st_size > 80 * 1024**2:
        raise ValueError(f"{path.name} exceeds input size limit")
    return json.loads(path.read_text(encoding="utf-8"))


def recipe_coeffs(recipe):
    record(recipe, "recipe", ["format", "name", "size", "keys"])
    if recipe["format"] != "table-reed/1":
        raise ValueError("expected format table-reed/1")
    label(recipe["name"], "voice name")
    size = frame_size(recipe["size"])
    keys = recipe["keys"]
    if not isinstance(keys, list) or not 1 <= len(keys) <= MAX_FRAMES:
        raise ValueError("provide 1–256 keyframes")
    pos, coefficients = [], np.zeros((len(keys), size // 2 + 1), dtype=complex)
    for i, key in enumerate(keys):
        record(key, f"key {i}", ["at", "name", "partials"], ["dc", "nyquist_cos"])
        pos.append(bounded(key["at"], "key position", 0, 1))
        label(key["name"], "key name")
        coefficients[i, 0] = bounded(key.get("dc", 0), "DC", -8, 8)
        coefficients[i, -1] = bounded(key.get("nyquist_cos", 0), "Nyquist cosine", -8, 8)
        seen = set()
        partials = key["partials"]
        if not isinstance(partials, list) or len(partials) > size // 2 - 1:
            raise ValueError(f"key {i} has invalid partial count")
        for p in partials:
            if not isinstance(p, list) or len(p) != 3:
                raise ValueError(f"key {i} partial must be [harmonic, amplitude, phase_degrees]")
            h = bounded(p[0], "harmonic", 1, size // 2 - 1, integer=True)
            if h in seen:
                raise ValueError(f"duplicate harmonic {h} in key {i}")
            seen.add(h)
            amplitude = bounded(p[1], "amplitude", 0, 8)
            phase = bounded(p[2], "phase degrees", -360000, 360000)
            coefficients[i, h] = amplitude * np.exp(1j * np.deg2rad((phase % 360) - 90))
    if pos[0] != 0 or (len(pos) > 1 and pos[-1] != 1) or any(a >= b for a, b in zip(pos, pos[1:])):
        raise ValueError("key positions must increase strictly from 0 to 1 (single key at 0)")
    return np.array(pos), coefficients


def mix_keys(positions, coeffs, wanted):
    if len(positions) == 1:
        return np.repeat(coeffs, len(wanted), axis=0)
    left = np.clip(np.searchsorted(positions, wanted, side="right") - 1, 0, len(positions)-2)
    portion = ((wanted - positions[left]) / (positions[left+1] - positions[left]))[:, None]
    return (1 - portion) * coeffs[left] + portion * coeffs[left+1]


def cycles(coeffs):
    size = 2 * (coeffs.shape[1] - 1)
    bins = coeffs.copy() * (size / 2)
    bins[:, [0, -1]] *= 2
    return np.fft.irfft(bins, axis=1)


def analyze(samples):
    size = samples.shape[1]
    coeffs = np.fft.rfft(samples, axis=1) * (2 / size)
    coeffs[:, 0] /= 2
    if size % 2 == 0:
        coeffs[:, -1] /= 2
    return coeffs


def pcm(x):
    q = np.clip(np.rint(x * PCM), -PCM, PCM-1).astype("<i4").ravel()
    return q.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()


def chunk(name, body):
    return name + struct.pack("<I", len(body)) + body + b"\0" * (len(body) % 2)


def write_wav(path, samples, rate=48000, stride=None):
    fmt = struct.pack("<HHIIHH", 1, 1, rate, rate * 3, 3, 24)
    header = chunk(b"fmt ", fmt)
    if stride:
        count = samples.size // stride
        markers = [struct.pack("<II4sIII", i+1, i*stride, b"data", 0, 0, i*stride) for i in range(count)]
        header += chunk(b"cue ", struct.pack("<I", count) + b"".join(markers))
    payload = chunk(b"data", pcm(samples))
    path.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(header) + len(payload)) + b"WAVE" + header + payload)


def read_audio(path):
    if path.stat().st_size > 32 * 1024**2:
        raise ValueError("wavetable input exceeds 32 MiB")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", WavFileWarning)
            warnings.filterwarnings("ignore", message=r"Chunk \(non-data\) not understood, skipping it\.",
                                    category=WavFileWarning)
            rate, samples = wavfile.read(path)
    except (ValueError, EOFError, struct.error, OSError, WavFileWarning) as exc:
        raise ValueError(f"unreadable WAV {path.name}: {exc}") from exc
    if samples.ndim != 1 or not 0 < samples.size <= MAX_FRAMES * MAX_INPUT_SIZE:
        raise ValueError("expected nonempty mono cycle data (maximum 256 × 16384 input samples)")
    if samples.dtype == np.uint8:
        x = (samples.astype(float) - 128) / 128
    elif np.issubdtype(samples.dtype, np.signedinteger):
        x = samples.astype(float) / (2 ** (samples.itemsize * 8 - 1))
    elif np.issubdtype(samples.dtype, np.floating):
        x = samples.astype(float)
    else:
        raise ValueError("unsupported WAV sample encoding")
    if not np.isfinite(x).all() or np.max(abs(x)) > 4:
        raise ValueError("WAV contains nonfinite values or sample levels above 4")
    return rate, x


def cue_body(path):
    with path.open("rb") as f:
        if f.read(4) != b"RIFF":
            raise ValueError("specify --size for WAV without little-endian RIFF cue points")
        f.seek(12)
        while hdr := f.read(8):
            if len(hdr) != 8:
                break
            kind, n = struct.unpack("<4sI", hdr)
            if kind != b"cue ":
                f.seek(n + n % 2, 1)
                continue
            if n < 4 or n > 4 + 24 * MAX_FRAMES:
                break
            body = f.read(n)
            if len(body) != n:
                break
            return body
    raise ValueError("no regular cycle cue points; specify --size in samples (one full cycle)")


def cue_size(path, total):
    body = cue_body(path)
    count = struct.unpack_from("<I", body)[0]
    if count and len(body) == 4 + 24 * count and total % count == 0:
        offsets = [offset for _, _, kind, block, start, offset in struct.iter_unpack("<II4sIII", body[4:])
                   if (kind, block, start) == (b"data", 0, 0)]
        if offsets == list(range(0, total, total // count)):
            return bounded(total // count, "input cycle size", 8, MAX_INPUT_SIZE, True)
    raise ValueError("no regular cycle cue points; specify --size in samples (one full cycle)")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fresh_file(path, action):
    """Publish a fully written file using an exclusive link in the destination directory."""
    if path.exists():
        raise ValueError(f"output already exists: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        action(temp)
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def write_spectrum(path, samples):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["frame", "harmonic", "peak_amplitude", "sine_phase_deg"])
        for i, row in enumerate(analyze(samples)):
            for h in np.flatnonzero(abs(row) >= 1e-7):
                c = row[h]
                out.writerow([i, h, f"{abs(c):.10g}", f"{((np.angle(c, deg=True)+270)%360-180):.6f}"])


def key_error(positions, key_waves, count):
    """Maximum unscaled cycle RMS over the whole piecewise-linear morph path."""
    if len(positions) == 1:
        return 0., 0
    grid = np.linspace(0, 1, count)
    if np.all(np.isin(positions, grid)):
        return 0., 0
    # The two paths agree at every physical grid point. Between breakpoints
    # their difference is affine, so an RMS maximum occurs at a source stop.
    physical = mix_keys(positions, key_waves, grid)
    difference = mix_keys(grid, physical, positions) - key_waves
    rms = np.sqrt(np.mean(difference**2, axis=1))
    idx = int(np.argmax(rms))
    return float(rms[idx]), idx


def choose_grid(positions, key_waves, requested, max_frames, tolerance_db):
    target_rms = 10**(bounded(tolerance_db, "fit target dBFS", -144, -12)/20)
    if requested is None:
        maximum = bounded(max_frames, "frame budget", len(positions), MAX_FRAMES, True)
        options = range(len(positions), maximum+1)
    else:
        options = [bounded(requested, "frame count", min(2,len(positions)), MAX_FRAMES, True)]
    best = None
    for count in options:
        error, key = key_error(positions, key_waves, count)
        if best is None or error < best[0]:
            best = (error, count, key)
        if error <= target_rms:
            break
    error, count, key = best
    return count, {"max_rms": error, "worst_key": key, "target_dbfs": tolerance_db,
                   "within_target": error <= target_rms}


def build(recipe_path, target, count=None, max_frames=MAX_FRAMES, tolerance_db=-72):
    recipe = load(recipe_path)
    positions, keys = recipe_coeffs(recipe)
    count, fit = choose_grid(positions, cycles(keys), count, max_frames, tolerance_db)
    if target.exists():
        raise ValueError(f"bank destination already exists: {target}")
    samples = cycles(mix_keys(positions, keys, np.linspace(0, 1, count)))
    peak = float(np.max(abs(samples)))
    gain = min(1, (PCM-1) / PCM / peak) if peak else 1.
    samples *= gain
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        bank = Path(staging) / "bank"
        (bank / "frames").mkdir(parents=True)
        dump(bank / "recipe.json", recipe)
        for i, row in enumerate(samples):
            write_wav(bank / "frames" / f"{i:03d}.wav", row)
        write_wav(bank / "packed.wav", samples, stride=recipe["size"])
        _, decoded = read_audio(bank / "packed.wav")
        write_spectrum(bank / "spectrum.csv", decoded.reshape(samples.shape))
        files = {p: digest(bank / p) for p in ("packed.wav", "recipe.json", "spectrum.csv")}
        dump(bank / "manifest.json", {"format":"table-reed-bank/1", "name":recipe["name"],
             "size":recipe["size"], "count":count, "common_gain":gain, "sha256":files, "fit":fit})
        os.rename(bank, target)
    status = "within target" if fit["within_target"] else "outside target"
    return (f"{target} | {count} frames × {recipe['size']} samples | gain {gain:.6g}"
            f" | worst key RMS {fit['max_rms']:.8g} FS ({status})")


def open_bank(bank):
    info = load(bank / "manifest.json")
    record(info, "manifest", ["format","name","size","count","common_gain","sha256"], ["fit"])
    if info["format"] != "table-reed-bank/1":
        raise ValueError("unknown bank format")
    size = frame_size(info["size"])
    count = bounded(info["count"], "frame count", 1, MAX_FRAMES, True)
    gain = bounded(info["common_gain"], "bank gain", 0, 1)
    files = ["packed.wav", "recipe.json", "spectrum.csv"]
    record(info["sha256"], "hash list", files)
    for name in files:
        if digest(bank / name) != info["sha256"][name]:
            raise ValueError(f"bank hash mismatch: {name}")
    rate, data = read_audio(bank / "packed.wav")
    if rate != 48000 or len(data) != size * count or cue_size(bank / "packed.wav", len(data)) != size:
        raise ValueError("packed WAV geometry disagrees with manifest")
    data = data.reshape(count, size)
    for i, row in enumerate(data):
        r, single = read_audio(bank / "frames" / f"{i:03d}.wav")
        if r != rate or not np.array_equal(single, row):
            raise ValueError(f"single-cycle frame {i} differs from packed WAV")
    recipe = load(bank / "recipe.json")
    positions, coeffs = recipe_coeffs(recipe)
    if recipe["size"] != size or recipe["name"] != info["name"]:
        raise ValueError("recipe and manifest disagree")
    if "fit" in info:
        fit = info["fit"]
        record(fit, "interpolation fit", ["max_rms", "worst_key", "target_dbfs", "within_target"])
        level = bounded(fit["target_dbfs"], "fit target dBFS", -144, -12)
        error, key = key_error(positions, cycles(coeffs), count)
        if (not math.isclose(bounded(fit["max_rms"], "fit RMS error", 0, 1e6), error, abs_tol=1e-12)
                or fit["worst_key"] != key or fit["within_target"] is not (error <= 10**(level/20))):
            raise ValueError("saved interpolation fit disagrees with source keyframes")
    expected = cycles(mix_keys(positions, coeffs, np.linspace(0, 1, count))) * gain
    if np.max(abs(expected - data)) > .5001 / PCM:
        raise ValueError("decoded cycles disagree with saved harmonic recipe")
    return info, data


def export_surge(bank, output):
    """Write a separate Surge wavetable using the bank's decoded, quantized samples."""
    info, frames = open_bank(bank)
    rate = 48000  # open_bank checks the rate of the packed file and every cycle
    size = info["size"]
    # Surge reads the cue interval before srge. A lone cue has no interval.
    cues = chunk(b"cue ", cue_body(bank / "packed.wav")) if len(frames) > 1 else b""
    payload = b"".join((
        chunk(b"fmt ", struct.pack("<HHIIHHH", 3, 1, rate, rate * 4, 4, 32, 0)),
        chunk(b"fact", struct.pack("<I", frames.size)),
        cues,
        chunk(b"srge", struct.pack("<II", 1, size)),
        chunk(b"data", frames.astype("<f4").tobytes(order="C")),
    ))
    wav = b"RIFF" + struct.pack("<I", 4 + len(payload)) + b"WAVE" + payload
    fresh_file(output, lambda path: path.write_bytes(wav))
    return f"{output} | Surge Float32 | {len(frames)} frames × {size} samples"


def recover(path, output, size, floor_db, target_size=None):
    _, samples = read_audio(path)
    size = cue_size(path, len(samples)) if size is None else bounded(size, "input cycle size", 8, MAX_INPUT_SIZE, True)
    if len(samples) % size or len(samples) // size > MAX_FRAMES:
        raise ValueError(f"{len(samples)} samples must be 1–256 whole cycles of {size}")
    if target_size is None:
        target_size = min(MAX_SIZE, max(64, 1 << (size - 1).bit_length()))
    frame_size(target_size)
    original = analyze(samples.reshape(-1, size))
    coeffs = np.zeros((len(original), target_size // 2 + 1), dtype=complex)
    shared = min(original.shape[1], coeffs.shape[1])
    coeffs[:, :shared] = original[:, :shared]
    # At target Nyquist only the cosine component survives sampling.
    coeffs[:, -1] = coeffs[:, -1].real
    threshold = 10 ** (bounded(floor_db, "noise floor dB", -180, -20) / 20)
    coeffs[abs(coeffs) < threshold] = 0

    # Compare the ideal resized design back on the source grid, before PCM quantization.
    lost = original.copy()
    lost[:, :shared] -= coeffs[:, :shared]
    loss_power = abs(lost)**2 / 2
    loss_power[:, 0] *= 2
    if size % 2 == 0:
        loss_power[:, -1] *= 2
    worst_rms = float(np.sqrt(np.max(np.sum(loss_power, axis=1))))
    keys = []
    for i, row in enumerate(coeffs):
        partials = [[h, float(abs(c)), float((np.angle(c, deg=True)+270)%360-180)]
                    for h, c in enumerate(row[1:-1], 1) if abs(c) >= threshold]
        key = {"at": i / max(1, len(coeffs)-1), "name": f"Frame {i+1}", "partials": partials}
        for name, c in (("dc",row[0]), ("nyquist_cos",row[-1])):
            if abs(c) >= threshold:
                key[name] = float(c.real)
        keys.append(key)
    recipe = {"format":"table-reed/1", "name":path.stem[:120] or "Imported", "size":target_size, "keys":keys}
    recipe_coeffs(recipe)
    fresh_file(output, lambda p: dump(p, recipe))
    return (f"{output} | {len(keys)} recovered frames | {size} → {target_size} samples/cycle"
            f" | threshold {floor_db:g} dBFS | max omitted RMS {worst_rms:.8g} FS")


def oscillate(data, hz, seconds, rate, start, finish, fade_ms):
    bounded(rate, "sample rate", 8000, 96000, True)
    bounded(hz, "pitch in Hz", 1, rate/2)
    if hz >= rate/2:
        raise ValueError("pitch must be strictly below Nyquist")
    bounded(seconds, "duration", 0.01, 30)
    bounded(start, "start position", 0, 1)
    bounded(finish, "end position", 0, 1)
    bounded(fade_ms, "fade in milliseconds", 0, 1000)
    count = round(seconds * rate)
    coeffs = analyze(data)
    limit = min(coeffs.shape[1]-1, math.ceil(rate / (2*hz))-1)
    harmonics = np.flatnonzero(np.max(abs(coeffs[:, :limit+1]), axis=0) > 1e-14)
    out = np.empty(count)
    for begin in range(0, count, 8192):
        index = np.arange(begin, min(count, begin+8192))
        pos = (start + (finish-start) * index / (count-1)) * (len(data)-1)
        left = np.clip(np.floor(pos).astype(int), 0, len(data)-1)
        right = np.minimum(left+1, len(data)-1)
        mix = np.clip(pos-left, 0, 1)
        angle = 2 * np.pi * np.remainder(index * hz / rate, 1)
        block = np.zeros(len(index))
        for h in harmonics:
            c = coeffs[left,h] * (1-mix) + coeffs[right,h] * mix
            block += c.real * np.cos(h*angle) - c.imag * np.sin(h*angle)
        out[begin:begin+len(index)] = block
    fade = min(round(fade_ms * rate/1000), count//2)
    if fade:
        window = np.sin(np.linspace(0, np.pi/2, fade))**2
        out[:fade] *= window
        out[-fade:] *= window[::-1]
    peak = float(np.max(abs(out)))
    gain = min(1, (PCM-1) / PCM / peak) if peak else 1.
    return out * gain, limit, gain


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    bake = commands.add_parser("build", help="bake evenly spaced single cycles and a cue-marked packed WAV")
    bake.add_argument("recipe", type=Path)
    bake.add_argument("bank", type=Path, help="new bank directory")
    frame_options = bake.add_mutually_exclusive_group()
    frame_options.add_argument("--frames", type=int, help="bake an exact physical frame count")
    frame_options.add_argument("--max-frames", type=int, default=MAX_FRAMES,
                               help="automatic grid budget, from the number of keys through 256")
    bake.add_argument("--tolerance-db", type=float, default=-72,
                      help="target maximum interpolation RMS in dBFS before common gain (default -72)")
    audit = commands.add_parser("audit", help="reopen and compare frames, packed WAV, hashes and recipe")
    audit.add_argument("bank", type=Path)
    surge = commands.add_parser("export-surge", help="export a separate Surge XT Float32 wavetable with frame length")
    surge.add_argument("bank", type=Path, help="existing Table Reed bank directory")
    surge.add_argument("output", type=Path, help="new WAV filename")
    render = commands.add_parser("scan", help="audition a bank as a pitched WAV")
    render.add_argument("bank", type=Path)
    render.add_argument("output", type=Path)
    render.add_argument("--hz", type=float, default=196)
    render.add_argument("--seconds", type=float, default=3)
    render.add_argument("--rate", type=int, default=48000)
    render.add_argument("--from", dest="start", type=float, default=0)
    render.add_argument("--to", dest="end", type=float, default=1)
    render.add_argument("--fade-ms", type=float, default=8)
    imp = commands.add_parser("import-wave", help="recover an editable harmonic recipe from mono WAV cycles")
    imp.add_argument("wav", type=Path)
    imp.add_argument("output", type=Path)
    imp.add_argument("--size", type=int, help="samples per cycle, required for unmarked WAVs")
    imp.add_argument("--target-size", type=int, help="destination cycle size, power of two from 64 to 4096")
    imp.add_argument("--floor-db", type=float, default=-120, help="discard partials below this dBFS peak")
    a = parser.parse_args()
    if a.cmd == "build":
        return build(a.recipe, a.bank, a.frames, a.max_frames, a.tolerance_db)
    if a.cmd == "import-wave":
        return recover(a.wav, a.output, a.size, a.floor_db, a.target_size)
    if a.cmd == "export-surge":
        return export_surge(a.bank, a.output)
    info, data = open_bank(a.bank)
    if a.cmd == "audit":
        return f"{info['name']} | verified {info['count']} frames × {info['size']} samples | packed peak {np.max(abs(data)):.6f}"
    scan, limit, gain = oscillate(data, a.hz, a.seconds, a.rate, a.start, a.end, a.fade_ms)
    fresh_file(a.output, lambda p: write_wav(p, scan, a.rate))
    return f"{a.output} | {len(scan)} samples | carrier harmonics ≤ {limit} | preview gain {gain:.6g}"


if __name__ == "__main__":
    try:
        print(run())
    except (OSError, ValueError, wave.Error) as err:
        sys.exit(f"table-reed: {err}")
