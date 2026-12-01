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


def spectrum(wav, frame, octave, rate, center_hz, width, centered, section_bounds):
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
    balance_errors = []
    for peak in peaks:
        a, b, c = np.log(np.maximum(power[peak - 1:peak + 2], 1e-18))
        correction = .5 * (a - c) / (a - 2 * b + c)
        hz = float((peak + correction) * sr / transform_size)
        if hz < max(40, 3 * sr / size):
            continue
        log_ratio = math.log2(hz / 220) - octave
        cents = (log_ratio - round(log_ratio)) * 1200
        if abs(cents) <= 38:
            # For an isolated octave component, left/right power balance is
            # (R² - L²)/(R² + L²). This tests the register assignment as well as width.
            channel_power = np.abs(fft[peak]) ** 2
            balance = float((channel_power[1] - channel_power[0]) / channel_power.sum())
            distance = math.log2(hz / center_hz)
            expected = math.sin(math.pi / 2 * width * math.tanh(.86 * distance))
            balance_errors.append(abs(balance - expected))
            detected.append({"hz": round(hz, 2), "error_cents": round(cents, 2),
                             "power_balance": round(balance, 3), "score_balance": round(expected, 3)})
    # Centered-channel equality belongs to the section containing the probe.
    # A Fourier window can extend into an adjacent, widening section.
    first = frame - size // 2
    begin, end = section_bounds
    here = data[max(0, begin - first):min(size, end - first)]
    channel_energy = np.sum(here * here, axis=0)
    mid_power = np.mean(np.square((here[:, 0] + here[:, 1]) / 2))
    side_power = np.mean(np.square((here[:, 1] - here[:, 0]) / 2))
    side_ratio = math.sqrt(side_power / max(mid_power, 1e-20))
    # A small deadband accommodates window leakage at moving harmonics. Wide
    # patches require a measurable side component. A centered patch permits 1 LSB.
    active = bool(np.min(channel_energy) > 0)
    side_ok = (np.max(np.abs(here[:, 0] - here[:, 1])) <= 1 / 32768
               if centered else width < .05 or side_ratio >= .015 * width)
    balance_ok = max(balance_errors, default=0) <= .28
    spatial = {"width": round(width, 4), "centered": centered, "two_active_channels": active,
               "side_mid_rms_ratio": round(side_ratio, 5), "peak_balance_ok": bool(balance_ok),
               "pass": bool(active and side_ok and balance_ok)}
    return {"frame": frame, "window_frames": size, "octave_peaks": detected, "spatial": spatial,
            "pass": len(detected) >= 2 and spatial["pass"]}


def inspect(score, directory):
    with (directory / "timing.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    sr, elapsed, pitch = score["sample_rate"], 0, 0
    boundaries, spectra = [], []
    patch = score["initial"].copy()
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
            motion = section.get("motion", "steady")
            probes = [(.5, "section midpoint")]
            if motion in ("push", "brake"):
                probes += [(.25, "first quarter"), (.75, "third quarter")]
            if travel:
                lo, hi = sorted([pitch, pitch + travel])
                for integer in range(math.floor(lo) + 1, math.ceil(hi)):
                    frac = (integer - pitch) / travel
                    if motion == "push":
                        frac = math.sqrt(frac)
                    elif motion == "brake":
                        frac = frac / (1 + math.sqrt(1 - frac))
                    for sgn in [-1, 1]:
                        # Inspect both sides, away from the outer file fades.
                        side = frac + sgn * min(.04 * sr / (end - start), .35 * min(frac, 1 - frac))
                        if 0.07 < (start + side * (end - start)) / sr < frames / sr - .13:
                            probes.append((side, f"octave {integer} {'before' if sgn < 0 else 'after'}"))
            center_from = patch["center_hz"]
            width_from = patch["stereo"]
            patch.update({k: section[k] for k in patch if k in section})
            for frac, label in sorted(probes):
                frame = start + round(frac * (end - start))
                u = (frame - start) / (end - start)
                fraction, speed = u, 1
                if motion == "push":
                    fraction, speed = u * u, 2 * u
                elif motion == "brake":
                    fraction, speed = 1 - (1 - u) ** 2, 2 * (1 - u)
                actual_pitch = pitch + travel * fraction
                blend = frac ** 2 * (3 - 2 * frac)
                center = center_from + (patch["center_hz"] - center_from) * blend
                width = width_from + (patch["stereo"] - width_from) * blend
                spectra.append({"section": i + 1, "probe": label, "score_oct": round(actual_pitch, 5),
                                **spectrum(wav, frame, actual_pitch, speed * travel * sr / (end - start),
                                           center, width, width_from == patch["stereo"] == 0, (start, end))})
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
