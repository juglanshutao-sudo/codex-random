"""Compile a section score into a stereo Shepard–Risset cue. Requires NumPy."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import wave

import numpy as np


REFERENCE = 220.0
CONTROLS = {"center_hz": (90, 1600), "span_oct": (1.5, 4.5),
            "reed": (0, 1), "stereo": (0, 1), "level": (0.02, 1)}
RATES = (16000, 22050, 24000, 32000, 44100, 48000)
FIELDS = ("section", "name", "start_frame", "end_frame", "start_seconds",
          "end_seconds", "start_oct", "end_oct")


def number(value, limits, label):
    if type(value) not in (int, float) or not limits[0] <= value <= limits[1]:
        raise ValueError(f"{label} must be a number from {limits[0]} to {limits[1]}")
    return value


def fields(obj, required, optional, label):
    if not isinstance(obj, dict):
        raise ValueError(f"{label} must be an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(f"{label}: missing {sorted(missing)}, unknown {sorted(unknown)}")


def name(value, label):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError(f"{label} must be a nonempty, single-line string")


def compile_score(score):
    fields(score, ["title", "sample_rate", "initial", "sections"], [], "score")
    name(score["title"], "title")
    sr = score["sample_rate"]
    if type(sr) is not int or sr not in RATES:
        raise ValueError(f"sample_rate must be one of {RATES}")
    initial = score["initial"]
    fields(initial, CONTROLS, [], "initial")
    for key, limits in CONTROLS.items():
        number(initial[key], limits, key)
    sections = score["sections"]
    if not isinstance(sections, list) or not 1 <= len(sections) <= 512:
        raise ValueError("sections must contain 1–512 entries")
    elapsed, frame, pitch = 0.0, 0, 0.0
    rows = []
    for index, section in enumerate(sections, 1):
        fields(section, ["name", "seconds", "travel_oct"], [*CONTROLS, "motion"], f"section {index}")
        name(section["name"], "section name")
        seconds = number(section["seconds"], (.15, 120), "seconds")
        travel = number(section["travel_oct"], (-64, 64), "travel_oct")
        motion = section.get("motion", "steady")
        if motion not in ("steady", "push", "brake"):
            raise ValueError(f"section {index}: motion must be steady, push or brake")
        peak_multiplier = 1 if motion == "steady" else 2
        if peak_multiplier * abs(travel) > 4 * seconds:
            raise ValueError(f"section {index}: travel exceeds four octaves/second")
        for key in CONTROLS.keys() & section.keys():
            number(section[key], CONTROLS[key], key)
        elapsed += seconds
        end = round(elapsed * sr)
        rows.append(dict(zip(FIELDS, [index, section["name"], frame, end, frame / sr,
                                      end / sr, pitch, pitch + travel])))
        pitch, frame = pitch + travel, end
    if elapsed > 900:
        raise ValueError("score exceeds 900 seconds")
    return sr, rows


def raised_gate(position):
    """Smoothly transition from 0 to 1 across the unit interval."""
    return .5 - .5 * np.cos(np.pi * np.clip(position, 0, 1))


def audible(freq, sr):
    # The actual harmonic frequency determines both gates.
    return raised_gate((freq - 15) / 15) * raised_gate((.46 * sr - freq) / (.10 * sr))


def blocks(score, rows, block_size=4096):
    sr = score["sample_rate"]
    phases = {}
    start_patch = score["initial"]
    final_frame = rows[-1]["end_frame"]
    for row, section in zip(rows, score["sections"]):
        length = row["end_frame"] - row["start_frame"]
        rate = section["travel_oct"] * sr / length
        slope = rate * np.log(2)
        motion = section.get("motion", "steady")
        end_patch = {k: section.get(k, v) for k, v in start_patch.items()}
        for offset in range(0, length, block_size):
            size = min(block_size, length - offset)
            sample = np.arange(size)
            t = np.arange(size + 1) / sr
            u = (offset + sample) / length
            blend = u * u * (3 - 2 * u)
            patch = {k: v + (end_patch[k] - v) * blend for k, v in start_patch.items()}
            first_oct = row["start_oct"] + rate * offset / sr
            octave = first_oct + rate * t[:-1]
            travel_end = first_oct + rate * size / sr
            if motion != "steady":
                # Samples and interval midpoints share the same continuous path.
                fraction = (offset + np.arange(2 * size + 1) / 2) / length
                progress = fraction ** 2 if motion == "push" else fraction * (2 - fraction)
                trajectory = row["start_oct"] + section["travel_oct"] * progress
                octave = trajectory[:-1:2]
                middle_oct = trajectory[1::2]
                first_oct, travel_end = trajectory[0], trajectory[-1]
            center = np.log2(patch["center_hz"] / REFERENCE)
            # Track identities are permanent across audible sections. A dropped
            # identity has crossed both a zero-valued edge and an extra guard band.
            low = math.floor(min(center - patch["span_oct"]) - max(first_oct, travel_end)) - 1
            high = math.ceil(max(center + patch["span_oct"]) - min(first_oct, travel_end)) + 1
            following = {}
            mix = np.zeros((size, 2))
            weights = np.zeros(size)
            cycle_time = np.expm1(slope * t) / slope if slope else t
            for voice in range(low, high + 1):
                distance = voice + octave - center
                weight = (1 + np.cos(np.pi * np.clip(distance / patch["span_oct"], -1, 1))) * .5
                f0 = REFERENCE * 2 ** (voice + first_oct)
                freq = REFERENCE * np.exp2(voice + octave)
                initial_phase = phases.get(voice, (voice * .381966011 + .173) % 1)
                if motion == "steady":
                    cycles = initial_phase + f0 * cycle_time
                else:
                    increments = REFERENCE * np.exp2(voice + middle_oct) / sr
                    cycles = initial_phase + np.r_[0., np.cumsum(increments)]
                following[voice] = cycles[-1] % 1
                angle = 2 * np.pi * cycles[:-1]
                tone = np.sin(angle) * audible(freq, sr)
                for harmonic, gain in ((3, .42), (5, .13)):
                    tone += gain * patch["reed"] * np.sin(harmonic * angle) * audible(harmonic * freq, sr)
                pan = np.pi / 4 * (1 + patch["stereo"] * np.tanh(.86 * distance))
                mix[:, 0] += weight * tone * np.cos(pan)
                mix[:, 1] += weight * tone * np.sin(pan)
                weights += weight
            phases = following
            pos = row["start_frame"] + offset + sample
            fade = raised_gate(pos / (.045 * sr)) * raised_gate((final_frame - 1 - pos) / (.12 * sr))
            gain = .89 * patch["level"] * fade / ((1 + .55 * patch["reed"]) * weights)
            yield np.rint(32767 * mix * gain[:, None]).astype("<i2")
        start_patch = end_patch


def render(score, output):
    sr, rows = compile_score(score)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output, suffix=".wav", delete=False) as tmp:
        path = tmp.name
    try:
        with wave.open(path, "wb") as stream:
            stream.setparams((2, 2, sr, 0, "NONE", "not compressed"))
            for block in blocks(score, rows):
                stream.writeframesraw(block.tobytes())
        os.replace(path, output / "cue.wav")
    finally:
        Path(path).unlink(missing_ok=True)
    with (output / "timing.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("output", type=Path, help="directory for cue.wav and timing.csv")
    args = parser.parse_args()
    try:
        piece = json.loads(args.score.read_text(encoding="utf-8"))
        ledger = render(piece, args.output)
    except (ValueError, OSError) as problem:
        parser.exit(2, f"score error: {problem}\n")
    print(f"{piece['title']} — {len(ledger)} sections, {ledger[-1]['end_seconds']:.3f} s → {args.output}")
