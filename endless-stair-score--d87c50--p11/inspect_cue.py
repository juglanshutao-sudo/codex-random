"""Read PCM and timing CSV back from disk; test scored spectral ridges and joins."""
import argparse
import csv
import json
import math
from pathlib import Path
import wave

import numpy as np


def read_window(wav, start, count):
    wav.setpos(start)
    return np.frombuffer(wav.readframes(count), dtype="<i2").reshape(-1, 2).astype(float) / 32768


def seam(wav, frame):
    radius = min(round(wav.getframerate() * .015), frame, wav.getnframes() - frame)
    y = read_window(wav, frame - radius, radius * 2)
    changes = np.max(np.abs(np.diff(y, n=2, axis=0)), axis=1)
    crossing = float(np.max(changes[radius - 2:radius]))
    neighbors = np.r_[changes[:radius - 2], changes[radius:]]
    local = float(np.quantile(neighbors, .995))
    ratio = crossing / max(local, 4 / 32768)
    return {"frame": frame, "curvature": crossing, "local_p995": local,
            "ratio": round(ratio, 4), "pass": ratio <= 2.5}


def spectrum(wav, frame, octave, rate):
    sr = wav.getframerate()
    size = round(sr * min(.14, .09 / max(.5, abs(rate))))
    size = min(size, frame * 2, (wav.getnframes() - frame) * 2)
    if size < 128:
        return {"frame": frame, "pass": False, "reason": "insufficient audio near file edge"}
    data = read_window(wav, frame - size // 2, size)
    transform_size = 1 << (4 * size - 1).bit_length()
    fft = np.fft.rfft(data * np.hanning(size)[:, None], n=transform_size, axis=0)
    power = np.sum(np.abs(fft) ** 2, axis=1)
    peaks = np.flatnonzero((power[1:-1] >= power[:-2]) & (power[1:-1] > power[2:])) + 1
    peaks = peaks[power[peaks] > power.max() * .003]  # within 25 dB of peak
    detected = []
    for peak in peaks:
        a, b, c = np.log(np.maximum(power[peak - 1:peak + 2], 1e-18))
        correction = .5 * (a - c) / (a - 2 * b + c)
        hz = float((peak + correction) * sr / transform_size)
        if hz < max(40, 3 * sr / size):
            continue
        log_ratio = math.log2(hz / 220) - octave
        cents = (log_ratio - round(log_ratio)) * 1200
        if abs(cents) <= 38:
            detected.append({"hz": round(hz, 2), "error_cents": round(cents, 2)})
    return {"frame": frame, "window_frames": size, "octave_peaks": detected,
            "pass": len(detected) >= 2}


def inspect(score, directory):
    with (directory / "timing.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    sr, elapsed, pitch = score["sample_rate"], 0, 0
    boundaries, spectra = [], []
    valid_timing = len(rows) == len(score["sections"])
    rms_power = np.zeros(2)
    peak, clips = 0, 0
    with wave.open(str(directory / "cue.wav"), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (2, 2, sr):
            raise ValueError("expected stereo PCM16 at the score sample rate")
        frames = wav.getnframes()
        expected_frames = round(sum(s["seconds"] for s in score["sections"]) * sr)
        if frames != expected_frames:
            raise ValueError(f"expected {expected_frames} frames; file has {frames}")
        for pos in range(0, frames, 65536):
            data = read_window(wav, pos, min(65536, frames - pos))
            rms_power += np.sum(data * data, axis=0)
            peak = max(peak, np.abs(data).max())
            clips += int(np.count_nonzero(np.abs(data) >= 32767 / 32768))
        for i, section in enumerate(score["sections"]):
            start = round(elapsed * sr)
            elapsed += section["seconds"]
            end = round(elapsed * sr)
            travel = section["travel_oct"]
            if i < len(rows):
                row = rows[i]
                valid_timing &= (row["name"] == section["name"] and int(row["section"]) == i + 1
                                 and int(row["start_frame"]) == start and int(row["end_frame"]) == end
                                 and abs(float(row["start_seconds"]) - start / sr) < 1e-9
                                 and abs(float(row["end_seconds"]) - end / sr) < 1e-9
                                 and abs(float(row["start_oct"]) - pitch) < 1e-9
                                 and abs(float(row["end_oct"]) - (pitch + travel)) < 1e-9)
            if i:
                boundaries.append(seam(wav, start))
            probes = [(.5, "section midpoint")]
            if travel:
                lo, hi = sorted([pitch, pitch + travel])
                for integer in range(math.floor(lo) + 1, math.ceil(hi)):
                    frac = (integer - pitch) / travel
                    for sgn in [-1, 1]:
                        # Inspect both sides, away from the outer file fades.
                        side = frac + sgn * min(.04 * sr / (end - start), .35 * min(frac, 1 - frac))
                        if 0.07 < (start + side * (end - start)) / sr < frames / sr - .13:
                            probes.append((side, f"octave {integer} {'before' if sgn < 0 else 'after'}"))
            for frac, label in sorted(probes):
                frame = start + round(frac * (end - start))
                actual_pitch = pitch + travel * (frame - start) / (end - start)
                spectra.append({"section": i + 1, "probe": label,
                                **spectrum(wav, frame, actual_pitch, travel * sr / (end - start))})
            pitch += travel
    passed = bool(valid_timing and peak > 0 and not clips
                  and all(s["pass"] for s in spectra + boundaries))
    return {"title": score["title"], "sample_rate": sr, "frames": frames, "seconds": frames / sr,
            "peak_dbfs": round(float(20 * np.log10(max(peak, 1e-12))), 3),
            "rms_dbfs": [round(float(10 * np.log10(max(p / frames, 1e-24))), 3) for p in rms_power],
            "clipped_samples": clips, "ledger_matches_score": bool(valid_timing),
            "seams": boundaries, "spectra": spectra, "pass": passed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        result = inspect(json.loads(args.score.read_text(encoding="utf-8")), args.directory)
    except (ValueError, KeyError, OSError, wave.Error) as exc:
        parser.exit(2, f"inspection error: {exc}\n")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["pass"] else 1)
