"""Render an editable two-hand brush score into PCM and a measured movement trace."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 24000
MATERIALS = {
    # Friction bands, body resonance, fine grain, projected texture spacing.
    "chalk": ((350, 1550), (2800, 9100), (155, 285), 1.05, 375),
    "vellum": ((220, 980), (1400, 5050), (113, 205), 0.50, 208),
}


def number(value, low, high, field):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{field} must be a finite number in [{low}, {high}]")
    return value


def validate(score):
    if not isinstance(score, dict) or score.get("format") != "brush-contact/1":
        raise ValueError('expected score format "brush-contact/1"')
    if not isinstance(score.get("title"), str) or not score["title"].strip():
        raise ValueError("title must be a nonempty string")
    bpm = number(score.get("bpm"), 25, 300, "bpm")
    length = number(score.get("beats"), 0.05, 90 * bpm / 60, "beats")
    if type(score.get("seed")) is not int or not 0 <= score["seed"] < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    if score.get("material") not in list(MATERIALS):
        raise ValueError(f"choose material from {', '.join(MATERIALS)}")
    strokes = score.get("strokes")
    if not isinstance(strokes, list) or len(strokes) > 512:
        raise ValueError("strokes must be a list of up to 512 strokes")
    ids = set()
    hand_end = {"L": 0, "R": 0}
    for i, stroke in enumerate(strokes):
        if not isinstance(stroke, dict):
            raise ValueError(f"stroke {i} must be an object")
        tag = stroke.get("id")
        if not isinstance(tag, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", tag) or tag in ids:
            raise ValueError(f"stroke {i} needs a unique 1–64 character word id")
        ids.add(tag)
        hand = stroke.get("hand")
        if hand not in ("L", "R"):
            raise ValueError(f"{tag}: use L or R for hand")
        start = number(stroke.get("at"), hand_end[hand], length, f"{tag}.at (order each hand by time)")
        points = stroke.get("points")
        if not isinstance(points, list) or not 2 <= len(points) <= 2048:
            raise ValueError(f"{tag}: specify 2–2048 points, [relative beat, x, y, pressure]")
        prev = -1
        for j, row in enumerate(points):
            if not isinstance(row, list) or len(row) != 4:
                raise ValueError(f"{tag} point {j}: expected [beat, x, y, pressure]")
            t = number(row[0], 0, 12 * bpm / 60, f"{tag}.point.beat")
            if (j == 0 and t != 0) or (j and (t - prev) * 60 / bpm < 1 / RATE):
                raise ValueError(f"{tag}: first point must start at 0 and points must advance by at least one sample")
            prev = t
            number(row[1], -1, 1, f"{tag}.x")
            number(row[2], -1, 1, f"{tag}.y")
            number(row[3], 0, 1, f"{tag}.pressure")
        end = start + prev
        if end > length + 1e-9:
            raise ValueError(f"{tag}: stroke exceeds score duration")
        hand_end[hand] = round(end, 12)


def band(signal, limits):
    return sosfilt(butter(2, limits, btype="bandpass", fs=RATE, output="sos"), signal)


def field(coordinate, density, table):
    """Linear sample of a stationary, periodic, non-uniform surface cross-section."""
    z = coordinate * density
    i = np.floor(z).astype(int)
    f = z - i
    return (1 - f) * table[i % len(table)] + f * table[(i + 1) % len(table)]


def voice(stroke, score, t):
    pts = np.asarray(stroke["points"])
    knot = pts[:, 0] * 60 / score["bpm"]
    curve = PchipInterpolator(knot, pts[:, 1:], axis=0)
    x, y, pressure = curve(t).T
    dx, dy, _ = curve.derivative()(t).T
    pressure = np.clip(pressure, 0, 1)
    speed = np.hypot(dx, dy)
    # Lay points toward the upper right. Against the lay bends more wires.
    direction = np.divide(0.92 * dx + 0.39 * dy, speed, out=np.zeros_like(speed), where=speed > 1e-9)
    bite = (1 + direction) / 2
    matte_band, fine_band, body_band, grain, density = MATERIALS[score["material"]]
    surf = np.random.default_rng(score["seed"])
    table = surf.uniform(-1, 1, 4096)
    seed = int.from_bytes(hashlib.blake2s(stroke["id"].encode(), digest_size=4).digest(), "little")
    rng = np.random.default_rng([score["seed"], seed])
    noise = rng.standard_normal(len(t))
    matte = band(noise, matte_band)
    fine = band(noise, fine_band)
    # Fixed spatial grain is re-encountered on return, with fresh bristle chatter.
    ridge = field(x + 0.38 * y, density, table) + 0.55 * field(y - 0.21 * x, density * 1.4, table)
    texture = 0.85 + 0.34 * field(x - y * 0.6, 24, table)
    body = band(noise + ridge * 0.7, body_band)
    mix = (matte * (0.86 + 0.22 * pressure) + fine * grain * (0.13 + 1.15 * bite)
           * (0.21 + 1.12 * pressure) + 0.27 * ridge + body * (0.7 + pressure))
    motion = np.tanh(speed / 1.8) ** 0.68
    edge = np.clip(np.minimum(t, knot[-1] - t) / 0.005, 0, 1)
    amp = pressure ** 0.80 * motion * (0.5 - 0.5 * np.cos(np.pi * edge))
    mono = 1.03 * amp * texture * mix
    pan = 0.48 + 0.22 * x + (0.07 if stroke["hand"] == "R" else -0.07)
    sound = np.column_stack((mono * np.cos(np.pi/2 * pan), mono * np.sin(np.pi/2 * pan)))
    trace = np.column_stack((x, y, pressure, dx, dy, speed, direction))
    return sound, trace


def read_score(path):
    path = path / "score.json" if path.is_dir() else path
    return json.loads(path.read_text(encoding="utf-8"))


def render(score, destination):
    validate(score)
    if destination.exists():
        raise ValueError(f"output already exists: {destination}. Choose a new directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    scale = RATE * 60 / score["bpm"]
    frames = int(math.ceil(score["beats"] * scale))
    mix = np.zeros((frames, 2))
    with tempfile.TemporaryDirectory(prefix=".brush-", dir=destination.parent) as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir()
        with (stage / "trajectory.csv").open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(("stroke", "hand", "seconds", "x", "y", "pressure", "dx_s", "dy_s", "speed_s", "along_lay"))
            for stroke in score["strokes"]:
                start = stroke["at"] * scale
                span = stroke["points"][-1][0] * scale
                first, stop = math.ceil(start), min(frames, math.ceil(start + span))
                times = (np.arange(first, stop) - start) / RATE
                sound, trace = voice(stroke, score, times)
                mix[first:stop] += sound
                for j in range(0, len(times), RATE // 100):
                    writer.writerow([stroke["id"], stroke["hand"], f"{(first+j)/RATE:.6f}",
                                     *(f"{v:.6f}" for v in trace[j])])
        # Fixed gain keeps differences between performances; bounded waveshaper avoids clipping.
        pcm = np.rint(np.tanh(mix) * 31128).astype(np.int16)
        wavfile.write(stage / "performance.wav", RATE, pcm)
        (stage / "score.json").write_text(json.dumps(score, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.rename(stage, destination)
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="a score JSON or a previously rendered bundle")
    parser.add_argument("--out", type=Path, required=True, help="new directory for WAV, score and motion")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--material", choices=MATERIALS)
    parser.add_argument("--bpm", type=float)
    args = parser.parse_args()
    try:
        score = read_score(args.score)
        if not isinstance(score, dict):
            raise ValueError("score must be a JSON object")
        for key in ("seed", "material", "bpm"):
            if getattr(args, key) is not None:
                score[key] = getattr(args, key)
        frames = render(score, args.out)
    except (ValueError, OSError) as error:
        parser.exit(2, f"brush: {error}\n")
    print(f"{score['title']} | {score['material']} | {frames/RATE:.3f}s | {args.out / 'performance.wav'}")


if __name__ == "__main__":
    main()
