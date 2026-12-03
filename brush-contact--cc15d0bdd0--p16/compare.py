"""Build three fixed-gain listening pairs from the same scored phrase."""
import argparse
import copy
import csv
import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from brush import RATE, read_score, render

SOURCE = Path(__file__).resolve().parent / "scores" / "soundings.json"
# Present control first for two pairs and second for one. The index withholds take names.
PAIRS = (("fan", "original", "reversed"), ("pressure", "light", "original"),
         ("material", "original", "vellum"))


def make_pairs(destination):
    if destination.exists():
        raise ValueError("choose a new destination for the listening set")
    destination.parent.mkdir(parents=True, exist_ok=True)
    source = read_score(SOURCE)
    marks = source["cue_points"]
    gesture = next(stroke for stroke in source["strokes"] if stroke["id"] == marks["stroke"])
    offsets = [(gesture["at"] + gesture["points"][marks[key]][0]) * 60 / source["bpm"]
               for key in ("fast_turn", "air_start", "land")]
    with tempfile.TemporaryDirectory(prefix=".soundings-", dir=destination.parent) as directory:
        temp = Path(directory)
        stage = temp / "set"
        stage.mkdir()
        clips = {}
        for name in ("original", "reversed", "light", "vellum"):
            score = copy.deepcopy(source)
            if name == "reversed":
                score["fan"] = "reversed"
            elif name == "light":
                for stroke in score["strokes"]:
                    for point in stroke["points"]:
                        point[3] *= 0.5
            elif name == "vellum":
                score["material"] = "vellum"
            bundle = temp / name
            render(score, bundle)
            _, clips[name] = wavfile.read(bundle / "performance.wav")
        montage = []
        position = 0
        with (stage / "index.csv").open("w", newline="") as times, (stage / "key.csv").open("w", newline="") as key:
            cues, answers = csv.writer(times), csv.writer(key)
            cues.writerow(("pair", "item", "start_s", "end_s", "fast_turn_s", "air_start_s", "land_s"))
            answers.writerow(("pair", "item", "changed_axis", "take", "pcm_sha256"))
            for pair, (axis, a, b) in enumerate(PAIRS, 1):
                for item, name in (("A", a), ("B", b)):
                    sound = clips[name]
                    t = position / RATE
                    cues.writerow([pair, item, *(f"{n:.3f}" for n in
                                      (t, t+len(sound)/RATE, *(t+offset for offset in offsets)))])
                    answers.writerow((pair, item, axis, name, hashlib.sha256(sound.tobytes()).hexdigest()))
                    montage.append(sound)
                    position += len(sound)
                    if (pair, item) != (len(PAIRS), "B"):
                        gap = round(RATE * (.30 if item == "A" else .65))
                        montage.append(np.zeros((gap, 2),dtype=np.int16))
                        position += gap
        wavfile.write(stage / "pairs.wav",RATE,np.concatenate(montage))
        os.rename(stage,destination)
    return position


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    try:
        frames = make_pairs(args.out)
    except (ValueError, OSError) as error:
        parser.exit(2,f"compare: {error}\n")
    print(f"{frames/RATE:.3f}s | {args.out / 'pairs.wav'}")
