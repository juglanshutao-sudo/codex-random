"""Offline score renderer. Usage: python render.py [--score-dir DIR] [--out DIR]."""
import argparse
import csv
import json
import math
import os
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from acoustics import RATE, ROOT, impulse, project, strike


def save(path, samples):
    pcm = np.rint(samples * 32767).astype("<i2")
    # Replace each file only after it has a valid WAV header and data chunk.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
    try:
        with wave.open(name, "wb") as target:
            target.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            target.writeframes(pcm.tobytes())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def render(folder, out):
    score = json.loads((folder / "score.json").read_text())
    rooms = json.loads((folder / "spaces.json").read_text())
    fields = {name: impulse(room) for name, room in rooms.items()}
    parts = score["parts"]
    with (folder / "phrases.csv").open() as f:
        phrases = list(csv.DictReader(f))
    if [p["at"] for p in parts] != sorted({p["at"] for p in parts}) or parts[0]["at"] != 0:
        raise ValueError("sections must start at 0 and increase")
    if any(Path(p["name"]).name != p["name"] for p in parts):
        raise ValueError("section names must be plain filenames")
    end = round(score["end_s"] * RATE)
    if parts[-1]["at"] * RATE >= end:
        raise ValueError("last section must start before end_s")
    mix = np.zeros((end, 2))
    cache = {}
    for line, row in enumerate(phrases, start=2):
        start, stretch, level, dry, send, pan = (float(row[k]) for k in ("start","stretch","level","direct","send","pan"))
        if not (0 <= start < end/RATE and stretch > 0 and -1 <= pan <= 1 and min(level, dry, send) >= 0):
            raise ValueError(f"phrases.csv:{line}: time, pan, or gain outside range")
        side = (pan + 1) * math.pi / 4
        direct = dry * np.array([math.cos(side), math.sin(side)])
        part = max((p for p in parts if p["at"] <= start), key=lambda p: p["at"])
        room = part["room"]
        for beat, letter in score["figures"][row["figure"]]:
            pos = round((start + stretch*beat) * RATE)
            voice = score["voices"][letter]
            note = voice["midi"] + int(row["semitones"])
            key = (room, note, voice["beater"])
            if key not in cache:
                source = strike(note, voice["beater"])
                cache[key] = source, project(source, fields[room])
            source, field = cache[key]
            if pos < 0 or pos + len(field) > end:
                raise ValueError(f"phrases.csv:{line}: increase end_s to leave the complete decay")
            gain = level * voice["accent"]
            mix[pos:pos+len(source)] += gain * source[:, None] * direct
            mix[pos:pos+len(field)] += gain * send * field
    peak = np.max(np.abs(mix))
    if not 0 < peak < np.inf:
        raise ValueError("score is silent or non-finite")
    mix *= .86 / peak

    # A single gain for the controls preserves level differences between projections.
    source = strike(score["voices"]["K"]["midi"], score["voices"]["K"]["beater"])
    controls = {"A-dry": np.repeat(source[:, None]/np.sqrt(2), 2, axis=1)}
    for key, room in (("B-passage","passage"), ("C-vacancy","vacancy")):
        controls[key] = project(source, fields[room])
    common = .75 / max(np.max(np.abs(x)) for x in controls.values())
    out.mkdir(parents=True, exist_ok=True)
    save(out / "three-doors.wav", mix)
    for i, part in enumerate(parts):
        stop = round(parts[i+1]["at"] * RATE) if i+1 < len(parts) else end
        save(out / (part["name"]+".wav"), mix[round(part["at"]*RATE):stop])
    count = max(map(len, controls.values())) + round(.50 * RATE)
    for name, values in controls.items():
        control = np.zeros((count, 2))
        pre = round(.25 * RATE)
        control[pre:pre+len(values)] = common * values
        save(out / (name+".wav"), control)
    print(f"{len(phrases)} phrases • {len(mix)/RATE:.2f} s • stereo PCM16/{RATE} Hz")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score-dir", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "audio")
    args = parser.parse_args()
    try:
        render(args.score_dir, args.out)
    except (ValueError, KeyError, OSError, IndexError) as e:
        sys.exit(f"Score error: {e}")
