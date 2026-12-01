"""Render the Grain Almanac. Only dependency: NumPy."""
import argparse
import csv
import json
import random
import re
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
WINDOWS = {"sine": 1, "hann": 2, "needle": 4}
CONTROLS = {"at": (0, 1), "density": (0.5, 80), "ms": (10, 500),
            "position": (0, 1), "pan": (-1, 1), "level": (0, 1)}
FIELDS = ("start_frame", "frames", "source_frame", "rate", "pan", "gain", "window", "attack")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value, lower, upper, label):
    require(type(value) in (float, int) and lower <= value <= upper, f"{label} requires {lower}..{upper}")


def validate(score):
    require(type(score) is dict and set(score) == {"sample_rate", "movements"}, "invalid score fields")
    require(type(score["sample_rate"]) is int and score["sample_rate"] in (24000, 44100, 48000), "unsupported sample_rate")
    moves = score["movements"]
    require(isinstance(moves, list) and 1 <= len(moves) <= 12, "expected 1..12 movements")
    ids = set()
    for m in moves:
        required = {"id", "title", "seed", "seconds", "window", "pitches", "reverse_chance",
                    "position_scatter", "pan_scatter", "jitter", "points"}
        require(type(m) is dict and set(m) == required, "unexpected movement fields")
        name = m["id"]
        require(type(name) is str and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", name)
                and name not in ids and name not in ("source", "comparison", "attack-study"), "invalid or duplicate id")
        ids.add(name)
        require(type(m["title"]) is str and bool(m["title"].strip()), "missing title")
        require(type(m["seed"]) is int, "seed must be integer")
        number(m["seconds"], 1, 120, "seconds")
        require(type(m["window"]) is str and m["window"] in WINDOWS, "unknown window")
        for k in ("reverse_chance", "position_scatter", "pan_scatter", "jitter"):
            number(m[k], 0, 1, k)
        require(type(m["pitches"]) is list and 1 <= len(m["pitches"]) <= 128, "expected 1..128 pitches")
        for pitch in m["pitches"]:
            number(pitch, -24, 24, "pitch")
        points = m["points"]
        require(type(points) is list and 2 <= len(points) <= 128, "expected 2..128 control points")
        last_at = None
        for index, point in enumerate(points):
            path = f"{name}.points[{index}]"
            require(type(point) is dict, f"{path}: expected an object")
            missing = sorted(CONTROLS.keys() - point.keys())
            extra = sorted(point.keys() - CONTROLS.keys() - {"attack"})
            require(not missing and not extra, f"{path}: missing {missing}, unexpected {extra}")
            for key, (lo, hi) in CONTROLS.items():
                number(point[key], lo, hi, f"{path}.{key} ({point[key]!r})")
            if "attack" in point:
                number(point["attack"], 0.05, 0.95, f"{path}.attack ({point['attack']!r})")
            at = point["at"]
            require(last_at is None or at > last_at,
                    f"{path}.at ({at}) must increase from previous value ({last_at})")
            if index in (0, len(points) - 1):
                boundary = int(index != 0)
                require(at == boundary, f"{path}.at ({at}) must be {boundary}")
            last_at = at


def original(sr):
    """Three strikes and bowed resonance, synthesized without sampled material."""
    t = np.arange(4 * sr) / sr
    result = np.zeros_like(t)
    for onset, weight, tuning in ((0.06, 1, 1), (1.35, 0.70, 1.003), (2.72, 0.84, 0.998)):
        u = np.maximum(0, t - onset)
        attack = -np.expm1(-u * 330)
        for ratio, strength, decay in ((1, 1, 1.55), (2.015, 0.45, 1.9), (3.28, 0.30, 2.6),
                                       (5.43, 0.27, 4.2), (8.21, 0.15, 5.0), (12.49, 0.11, 9)):
            phase = 2 * np.pi * 195.998 * ratio * tuning * u
            result += weight * strength * np.sin(phase) * attack * np.exp(-decay * u)
    swell = np.sin(np.pi * t / 4)**2
    result += 0.19 * swell * np.sin(2 * np.pi * 293.665 * t + 0.7 * np.sin(2 * np.pi * 2.1 * t))
    result *= np.minimum(1, (4 - t - 1 / sr) / 0.09).clip(0, 1)
    return np.rint(result * (26500 / np.max(np.abs(result)))).astype("<i2")


def schedule(m, sr, src_len):
    rng = random.Random(m["seed"])
    points = m["points"]
    duration = round(m["seconds"] * sr)
    times = [p["at"] for p in points]
    curves = {key: [p[key] for p in points] for key in CONTROLS if key != "at"}
    curves["attack"] = [p.get("attack", 0.5) for p in points]
    clock = 0.02
    events = []
    while clock < duration / sr:
        x = clock / m["seconds"]
        c = {k: float(np.interp(x, times, values)) for k, values in curves.items()}
        start = round(clock * sr)
        n = min(round(c["ms"] * sr / 1000), duration - start)
        if n < 3:
            break
        rate = 2 ** (m["pitches"][len(events) % len(m["pitches"])] / 12)
        if rng.random() < m["reverse_chance"]:
            rate = -rate
        position = np.clip(c["position"] + rng.uniform(-1, 1) * m["position_scatter"], 0, 1)
        span = abs(rate) * (n - 1)
        read = float(position * (src_len - 1 - span) + (span if rate < 0 else 0))
        pan = float(np.clip(c["pan"] + rng.uniform(-1, 1) * m["pan_scatter"], -1, 1))
        gain = c["level"] * rng.uniform(0.75, 1)
        events.append((start, n, read, rate, pan, gain, m["window"], c["attack"]))
        clock += (1 + 0.85 * rng.uniform(-1, 1) * m["jitter"]) / c["density"]
    return events


def grain_window(n, shape, attack):
    if attack == 0.5:
        phase = np.linspace(0, np.pi, n)
    else:
        peak = min(n - 2, max(1, round(attack * (n - 1))))
        phase = np.concatenate((np.linspace(0, np.pi / 2, peak + 1),
                                np.linspace(np.pi / 2, np.pi, n - peak)[1:]))
    return np.sin(phase)**WINDOWS[shape]


def mix(source, frames, events):
    y = np.zeros((frames, 2))
    for start, n, read, rate, pan, gain, window, attack in events:
        positions = np.clip(read + np.arange(n) * rate, 0, len(source) - 1)
        low = positions.astype(int)
        fraction = positions - low
        grain = source[low] * (1 - fraction) + source[np.minimum(low + 1, len(source) - 1)] * fraction
        window_values = grain_window(n, window, attack)
        angle = (pan + 1) * np.pi / 4
        y[start:start+n] += (grain * gain * window_values)[:, None] * [np.cos(angle), np.sin(angle)]
    return y


def pcm(y, scale=None):
    peak = np.max(np.abs(y))
    scale = (27852 / peak if peak else 0) if scale is None else scale
    return np.rint(y * scale).astype("<i2")


def write_wav(path, sr, data):
    with wave.open(str(path), "wb") as f:
        f.setparams((1 if data.ndim == 1 else data.shape[1], 2, sr, 0, "NONE", "not compressed"))
        f.writeframes(data.tobytes())


def comparison(source, sr):
    clips = []
    counts = []
    for stride, window in ((4, "hann"), (1, "hann"), (4, "needle"), (1, "needle")):
        events = []
        for i in range(36):
            if i % stride:
                continue
            events.append((round((0.06 + i / 18) * sr), round(0.16 * sr),
                           round(0.09 * sr), 1, 0, 0.8, window, 0.5))
        clips.append(mix(source, round(2.4 * sr), events))
        counts.append(len(events))
    return pcm(np.concatenate(clips)), counts


def attack_study(source, sr):
    cells = []
    for attack in (0.15, 0.50, 0.85):
        events = [(round(onset * sr), round(0.30 * sr), round(0.09 * sr),
                   1, 0, 0.8, "hann", attack) for onset in (0.07, 0.56)]
        cells.append(mix(source, sr, events))
    return pcm(np.concatenate(cells))


def render(score, folder):
    sr = score["sample_rate"]
    source_pcm = original(sr)
    write_wav(folder / "source.wav", sr, source_pcm)
    source = source_pcm.astype(float) / 32768
    summary = {}
    for m in score["movements"]:
        events = schedule(m, sr, len(source))
        y = mix(source, round(m["seconds"] * sr), events)
        data = pcm(y)
        write_wav(folder / (m["id"] + ".wav"), sr, data)
        with (folder / (m["id"] + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            writer.writerows(events)
        summary[m["id"]] = {"title": m["title"], "grains": len(events), "frames": len(data),
                            "peak_pcm": int(np.max(np.abs(data)))}
    ab, counts = comparison(source, sr)
    write_wav(folder / "comparison.wav", sr, ab)
    summary["comparison"] = {"seconds_per_cell": 2.4, "grain_counts": counts}
    write_wav(folder / "attack-study.wav", sr, attack_study(source, sr))
    summary["attack-study"] = {"seconds_per_cell": 1, "attack": [0.15, 0.5, 0.85],
                               "grain_ms": 300, "onsets_seconds": [0.07, 0.56]}
    (folder / "render.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, default=ROOT / "score.json")
    parser.add_argument("--out", type=Path, required=True, help="new folder for this performance")
    args = parser.parse_args()
    try:
        score = json.loads(args.score.read_text(encoding="utf-8"))
        validate(score)
        require(not args.out.exists(), "choose a new output folder")
        with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
            stage = Path(temp) / "audio"
            stage.mkdir()
            render(score, stage)
            stage.rename(args.out)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"render: {exc}\n")


if __name__ == "__main__":
    main()
