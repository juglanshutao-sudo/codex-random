"""Score renderer for Glass Harbor. Run from any directory with --help."""
import argparse
import csv
import hashlib
import json
import math
import re
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RATE = 24000
GESTURES = {
    # attack seconds, tail length, continuous contact noise, orbital speed
    "brush": (.26, 1.05, .033, 1.55),
    "circle": (.65, 1.65, .015, .90),
    "catch": (.055, .73, .072, 2.45),
}
FIELDS = "scene id voice start_s hold_s dry_note water gesture pressure detune_cents".split()


def bounded(value, low, high, name):
    number = float(value)
    if not low <= number <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return number


def dry_hz(note):
    match = re.fullmatch(r"([A-G])(#?)([2-6])", note)
    if not match:
        raise ValueError(f"invalid pitch {note!r}, use C2 through B6 with optional sharp")
    name, sharp, octave = match.groups()
    midi = 12 * (int(octave) + 1) + "C D EF G A B".index(name) + bool(sharp)
    return 440 * 2 ** ((midi - 69) / 12)


def fundamental(e):
    return dry_hz(e["dry_note"]) * 2 ** (e["detune_cents"] / 1200) / math.sqrt(1 + .55 * e["water"] ** 2)


def load(album_path, score_path):
    album = json.loads(album_path.read_text(encoding="utf-8"))
    scenes = album["scenes"]
    voices = album["voices"]
    if not 1 <= len(scenes) <= 12 or set(voices) != {"keel", "rail", "lamp"}:
        raise ValueError("supply 1–12 scenes and the keel, rail and lamp parts")
    if not isinstance(album["seed"], int) or not isinstance(album["title"], str):
        raise ValueError("invalid album seed or title")
    by_scene = {}
    for scene in scenes:
        sid = scene["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid) or sid in by_scene:
            raise ValueError(f"invalid or duplicate scene ID {sid!r}")
        scene["seconds"] = bounded(scene["seconds"], 2, 180, "seconds")
        scene["room"] = bounded(scene["room"], 0, .8, "room")
        if not all(isinstance(scene[k], str) for k in ("title", "cue")):
            raise ValueError("scene title and cue must be text")
        by_scene[sid] = scene
    for v in voices.values():
        v["pan"] = bounded(v["pan"], -1, 1, "pan")
        v["brightness"] = bounded(v["brightness"], .3, 2, "brightness")
    events, ids = [], set()
    with score_path.open(newline="", encoding="utf-8") as score:
        rows = csv.DictReader(score)
        if rows.fieldnames != FIELDS:
            raise ValueError("unexpected CSV header; preserve the supplied column order")
        for row, e in enumerate(rows, 2):
            try:
                scene = by_scene[e["scene"]]
                if e["voice"] not in voices or e["gesture"] not in GESTURES:
                    raise ValueError("unknown voice or gesture")
                if not re.fullmatch(r"[a-zA-Z0-9_-]{1,30}", e["id"]) or e["id"] in ids:
                    raise ValueError("event IDs must be short, unique ASCII identifiers")
                if None in e or any(v is None for v in e.values()):
                    raise ValueError("incorrect field count")
                for field, lo, hi in (("start_s", 0, scene["seconds"]), ("hold_s", .09, 45),
                                      ("water", 0, 1), ("pressure", .05, 1), ("detune_cents", -60, 60)):
                    e[field] = bounded(e[field], lo, hi, field)
                if e["start_s"] + e["hold_s"] > scene["seconds"]:
                    raise ValueError("contact extends past the scene end")
                e["hz"] = fundamental(e)
            except (KeyError, ValueError, TypeError) as error:
                raise ValueError(f"score row {row}: {error}") from error
            events.append(e)
            ids.add(e["id"])
    for scene in scenes:
        scene_events = [e for e in events if e["scene"] == scene["id"]]
        if not scene_events:
            raise ValueError(f"empty scene {scene['id']}")
        for voice in voices:
            free_at = 0
            for e in sorted((e for e in scene_events if e["voice"] == voice), key=lambda e: e["start_s"]):
                if e["start_s"] < free_at - 1e-9:
                    raise ValueError(f"overlapping contacts for {voice} at {e['id']}")
                free_at = e["start_s"] + e["hold_s"]
    return album, events


def stroke(e, voice, seed):
    attack, tail, rasp, turn = GESTURES[e["gesture"]]
    hold, fill, pressure = e["hold_s"], e["water"], e["pressure"]
    t = np.arange(round((hold + tail) * RATE)) / RATE
    # Keep an event's hand motion stable when a different stroke is edited or moved.
    tag = hashlib.sha256(f"{seed}/{e['id']}".encode()).digest()[:8]
    rng = np.random.default_rng(int.from_bytes(tag, "little"))
    angle = rng.uniform(0, 2 * np.pi)
    attack = min(attack / (.65 + pressure * .55), hold * .72)
    build = np.sin(.5 * np.pi * np.minimum(1, t / attack)) ** 2
    released = np.maximum(0, t - hold)
    orbit = 2 * np.pi * turn * t + angle
    hand = 1 + .075 * np.sin(orbit) + .025 * np.sin(2 * orbit + .4)
    pitch_motion = 1 + .00065 * np.sin(orbit) - .0035 * np.exp(-t / .12)
    phase = 2 * np.pi * e["hz"] / RATE * np.cumsum(pitch_motion)
    y = np.zeros(len(t))
    for ratio, gain, decay in ((1, 1, 1), (2.66, .17, 1.34), (4.71, .084, 1.73), (7.12, .045, 2.10)):
        upper = ratio > 1
        ratio *= 1 + (.012 * fill if upper else 0)
        if ratio * e["hz"] > RATE * .46:
            continue
        strength = gain * (voice["brightness"] * (1.25 - .65 * fill) if upper else 1)
        # The initial grip briefly brings upper modes forward.
        bite = 1 + (1.7 * pressure * np.exp(-t / .22) if upper else 0)
        y += strength * bite * np.sin(phase * ratio + .22 * upper) * np.exp(-5.6 * decay * released / tail)
    # Band-shaped friction creaks arrive on each traversal of the rim.
    noise = rng.normal(size=len(t))
    short = np.convolve(noise, np.ones(4) / 4, mode="same")
    long = np.convolve(noise, np.ones(26) / 26, mode="same")
    grain = (.5 + .5 * np.cos(orbit)) ** 10
    friction = (short - long) * rasp * (1 + 2.5 * grain + 4 * np.exp(-t / .07))
    y = (y * hand + friction * np.exp(-released / .024)) * build * pressure
    y *= np.minimum(1, (len(t) - np.arange(len(t)) - 1) / (RATE * .025))
    pan = (voice["pan"] + 1) * np.pi / 4
    return y[:, None] * np.array([math.cos(pan), math.sin(pan)])


def mix(scene, events, album):
    data = np.zeros((round(scene["seconds"] * RATE), 2))
    for e in events:
        x = stroke(e, album["voices"][e["voice"]], album["seed"])
        start = round(e["start_s"] * RATE)
        end = min(len(data), start + len(x))
        data[start:end] += x[:end - start]
    wet = np.zeros_like(data)
    for delay, level, cross in ((.039, .37, True), (.074, .21, False), (.139, .14, True), (.241, .09, False)):
        d = round(RATE * delay)
        reflection = data[:-d, ::-1] if cross else data[:-d]
        wet[d:] += level * reflection
    data += wet * scene["room"]
    fade = min(len(data), round(RATE * .45))
    data[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return data


def master_gain(data):
    # Common mastering gain preserves differences between movements. Only a
    # performance exceeding the ceiling receives additional attenuation.
    return min(.52, .88 / max(.001, np.max(abs(data))))


def encode(path, data, gain):
    pcm = np.rint(data * gain * 32767).astype("<i2")
    with wave.open(str(path), "wb") as sink:
        sink.setparams((2, 2, RATE, len(pcm), "NONE", "PCM"))
        sink.writeframes(pcm.tobytes())
    return np.max(abs(pcm.astype(int))) / 32768


def export(album, events, dest):
    from scoresheet import print_score

    dest.mkdir(parents=True, exist_ok=True)
    sheet_rows = []
    for scene in album["scenes"]:
        selected = sorted((e for e in events if e["scene"] == scene["id"]), key=lambda e: e["start_s"])
        data = mix(scene, selected, album)
        path = dest / (scene["id"] + ".wav")
        peak = encode(path, data, master_gain(data))
        for e in selected:
            sheet_rows.append({**e, "hz": round(e["hz"], 4), "contact_end_s": round(e["start_s"] + e["hold_s"], 4)})
        print(f"{path.name}  {len(data)/RATE:.2f}s  {len(selected)} strokes  {peak:.4f} peak")
    with (dest / "event-sheet.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS + ["hz", "contact_end_s"])
        writer.writeheader()
        writer.writerows(sheet_rows)
    print_score(album, events, dest / "parts.pdf")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--album", type=Path, default=ROOT / "album.json")
    p.add_argument("--score", type=Path, default=ROOT / "score.csv")
    p.add_argument("--out", type=Path, default=ROOT / "release")
    a = p.parse_args()
    try:
        album, events = load(a.album, a.score)
        from publish import transaction
        with transaction(a.out) as stage:
            export(album, events, stage)
    except (OSError, ValueError, KeyError, TypeError) as error:
        p.exit(2, f"render: {error}\n")


if __name__ == "__main__":
    main()
