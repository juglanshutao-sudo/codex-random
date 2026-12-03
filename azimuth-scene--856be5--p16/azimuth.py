"""Offline horizontal binaural rendering of mono PCM WAVE files."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np


class SceneError(ValueError):
    pass


def number(value, field):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise SceneError(f"{field} needs a finite number")
    return float(value)


def file_ref(base, value):
    if not isinstance(value, str) or not value:
        raise SceneError("file paths must be non-empty strings")
    return base / value


@contextmanager
def pcm_file(path, channels):
    with wave.open(str(path), "rb") as audio:
        if audio.getnchannels() != channels:
            raise SceneError(f"{path.name}: expected {channels} channel(s)")
        if audio.getsampwidth() not in (1, 2, 3, 4) or audio.getcomptype() != "NONE":
            raise SceneError(f"{path.name}: expected 8/16/24/32-bit integer PCM")
        if audio.getnframes() < 1 or audio.getframerate() < 1:
            raise SceneError(f"{path.name}: empty or invalid audio")
        yield audio


def read_frames(audio, n):
    width, channels = audio.getsampwidth(), audio.getnchannels()
    data = audio.readframes(n)
    if len(data) != n * width * channels:
        raise SceneError("truncated PCM data")
    if width == 1:
        values = np.frombuffer(data, np.uint8).astype(np.int16) - 128
    elif width == 3:
        b = np.frombuffer(data, np.uint8).reshape(-1, 3).astype(np.int32)
        packed = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        values = (packed ^ 0x800000) - 0x800000
    else:
        values = np.frombuffer(data, f"<i{width}")
    return values.reshape(-1, channels) / float(1 << (8 * width - 1))


def read_ir(base, value, channels, rate):
    path = file_ref(base, value)
    with pcm_file(path, channels) as audio:
        if audio.getframerate() != rate:
            raise SceneError(f"{path.name}: sample rate {audio.getframerate()} differs from source {rate}")
        return read_frames(audio, audio.getnframes())


def json_load(path):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise SceneError(f"{path.name}: repeated JSON field {key!r}")
            result[key] = value
        return result
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(obj, dict):
        raise SceneError(f"{path.name}: expected a JSON object")
    return obj


def load_bank(path, rate):
    doc = json_load(path)
    if doc.get("provenance") not in ("synthetic", "measured") or not isinstance(doc.get("credit"), str) or not doc["credit"].strip():
        raise SceneError("bank needs provenance synthetic/measured and a credit")
    entries = doc.get("directions")
    if not isinstance(entries, list) or len(entries) < 2:
        raise SceneError("at least two directions required")
    records = {}
    files = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise SceneError("invalid direction entry")
        angle = number(entry.get("deg"), "deg") % 360
        if angle in records:
            raise SceneError(f"duplicate direction {angle} after modulo 360")
        keys = set(entry)
        if keys == {"deg", "stereo"}:
            ir = read_ir(path.parent, entry["stereo"], 2, rate)
            files.append(file_ref(path.parent, entry["stereo"]))
        elif keys == {"deg", "left", "right"}:
            ears = [read_ir(path.parent, entry[k], 1, rate)[:, 0] for k in ("left", "right")]
            ir = np.zeros((max(map(len, ears)), 2))
            for ch, ear in enumerate(ears):
                ir[:len(ear), ch] = ear
            files.extend(file_ref(path.parent, entry[k]) for k in ("left", "right"))
        else:
            raise SceneError("direction needs deg and either stereo or left/right")
        records[angle] = ir
    angles = np.array(sorted(records))
    return angles, [records[a] for a in angles], doc, files


def track_arrays(scene):
    keys = scene.get("keyframes")
    if not isinstance(keys, list) or not keys:
        raise SceneError("at least one keyframe required")
    times, degrees, gains = [], [], []
    for key in keys:
        if not isinstance(key, dict) or set(key) - {"time", "deg", "gain"}:
            raise SceneError("invalid keyframe fields")
        t = number(key.get("time"), "time")
        deg = number(key.get("deg"), "deg") % 360
        gain = number(key.get("gain", 1), "gain")
        if t < 0 or (times and t <= times[-1]) or not 0 <= gain <= 16:
            raise SceneError("keyframe times must increase from >=0 and linear gains must be in [0,16]")
        if degrees:
            delta = (deg - degrees[-1]) % 360
            deg = degrees[-1] + (delta if delta <= 180 else delta - 360)
        times.append(t)
        degrees.append(deg)
        gains.append(gain)
    return times, degrees, gains


def weights(angles, az):
    hi = np.searchsorted(angles, az, side="right") % len(angles)
    lo = (hi - 1) % len(angles)
    mix = ((az - angles[lo]) % 360) / ((angles[hi] - angles[lo]) % 360)
    return lo, hi, mix


def render_blocks(reader, source_frames, rate, angles, irs, track, block):
    """Overlap-save using one shared input history, including for newly active IRs."""
    if block < 1:
        raise SceneError("block size must be positive")
    length = max(map(len, irs))
    fft_size = 1 << (block + length - 2).bit_length()
    spectra = [np.fft.rfft(h, fft_size, axis=0) for h in irs]
    history = np.zeros(length - 1)
    total = source_frames + length - 1
    times, degrees, gains = track
    for start in range(0, total, block):
        n = min(block, total-start)
        fresh = np.zeros(n)
        count = max(0, min(n, source_frames-start))
        if count:
            fresh[:count] = reader(count)
        window = np.concatenate((history, fresh))
        spectrum = np.fft.rfft(window, fft_size)
        if length > 1:
            history = window[1-length:]
        t = np.arange(start, start+n) / rate
        az = np.interp(t, times, degrees) % 360
        lo, hi, mix = weights(angles, az)
        result = np.zeros((n, 2))
        used = np.zeros(len(angles), dtype=np.int64)
        for index in np.union1d(lo, hi):
            w = (lo == index)*(1-mix) + (hi == index)*mix
            used[index] = np.count_nonzero(w)
            if used[index]:
                conv = np.fft.irfft(spectrum[:, None] * spectra[index], fft_size, axis=0)
                result += w[:, None]*conv[length-1:length-1+n]
        yield result * np.interp(t, times, gains)[:, None], used


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def run(scene_path, output, block):
    if output.exists():
        raise SceneError(f"output directory already exists: {output}")
    base = scene_path.parent
    scene = json_load(scene_path)
    if set(scene) - {"title", "source", "bank", "keyframes"}:
        raise SceneError("unknown scene fields")
    src = file_ref(base, scene.get("source"))
    bank = file_ref(base, scene.get("bank"))
    track = track_arrays(scene)
    with pcm_file(src, 1) as reader:
        rate, frames = reader.getframerate(), reader.getnframes()
        angles, irs, bank_doc, ir_files = load_bank(bank, rate)
        tail = max(map(len, irs)) - 1
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".azimuth-") as temp:
            staging = Path(temp) / "render"
            staging.mkdir()
            audio_path = staging / "stereo.wav"
            peak = np.zeros(2)
            used = np.zeros(len(angles), dtype=np.int64)
            clips = 0
            with wave.open(str(audio_path), "wb") as dest:
                dest.setparams((2, 2, rate, 0, "NONE", "not compressed"))
                for stereo, counts in render_blocks(lambda n: read_frames(reader, n)[:, 0], frames, rate, angles, irs, track, block):
                    used += counts
                    peak = np.maximum(peak, np.max(abs(stereo), axis=0))
                    pcm = np.rint(stereo * 32768)
                    clips += int(np.count_nonzero((pcm < -32768) | (pcm > 32767)))
                    dest.writeframesraw(np.clip(pcm, -32768, 32767).astype("<i2").tobytes())
            report = dict(rate_hz=rate, source_frames=frames, tail_frames=tail, output_frames=frames+tail,
                          peak_before_pcm_lr=peak.tolist(), clipped_channel_samples=clips,
                          active_output_frames_by_degree={str(float(a)): int(c) for a, c in zip(angles, used)},
                          provenance=bank_doc["provenance"], credit=bank_doc["credit"], block=block,
                          scene=scene, input_sha256={os.path.relpath(p, base): digest(p) for p in [scene_path, src, bank, *ir_files]},
                          stereo_sha256=digest(audio_path))
            (staging/"report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
            staging.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path, help="new directory for stereo.wav and report.json")
    parser.add_argument("--block", type=int, default=1024, help="FFT output block length in frames")
    args = parser.parse_args()
    try:
        report = run(args.scene, args.output, args.block)
    except (OSError, EOFError, ValueError, wave.Error) as exc:
        parser.exit(2, f"scene error: {exc}\n")
    print(f"{args.output}/stereo.wav | {report['rate_hz']} Hz | {report['output_frames']} frames | "
          f"peak L/R {report['peak_before_pcm_lr'][0]:.4f}/{report['peak_before_pcm_lr'][1]:.4f} | "
          f"clipped {report['clipped_channel_samples']}")


if __name__ == "__main__":
    main()
