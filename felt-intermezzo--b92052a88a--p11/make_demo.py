"""Rebuild the released pair, solo triptych, and chart from the performance score."""
import argparse
import copy
import csv
import json
from pathlib import Path

import numpy as np

from export_files import export_set
from intermezzo import RATE, chart, pitch, render, write_wav

ROOT = Path(__file__).resolve().parent


def phrase_score(score, number):
    """Extract the common upper-voice theme from the opening five beats."""
    phrase = copy.deepcopy(score)
    phrase["notes"] = [r for r in score["notes"] if r[0] < 5 and r[1][-1] in ("4", "5")]
    phrase["states"] = [copy.deepcopy(score["states"][number])]
    phrase["states"][0]["beat"] = 0
    return phrase


def render_release(files):
    score = json.loads((ROOT/"scores/intermezzo.json").read_text())
    write_wav(files["intermezzo.wav"], render(score))
    write_wav(files["unprepared.wav"], render(score, bare=True))
    (files["preparations.svg"]).write_text(chart(score))
    with (files["performance.tsv"]).open("w", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(["beat", "seconds", "voice", "key", "held_beats", "velocity"])
        for beat, key, hold, velocity in score["notes"]:
            voice = "bass" if pitch(key) < 60 else "treble"
            writer.writerow([beat, f"{beat * 60 / score['tempo']:.3f}", voice, key, hold, velocity])
    blocks = []
    cues = []
    for index in (0, 1, 3):
        phrase = phrase_score(score, index)
        if blocks:
            blocks.append(np.zeros((int(RATE*.6), 2)))
        cues.append([sum(len(block) for block in blocks) / RATE, phrase["states"][0]["cue"]])
        blocks.append(render(phrase))
    write_wav(files["triptych.wav"], np.concatenate(blocks))
    (files["triptych-cues.json"]).write_text(json.dumps(cues, indent=2)+"\n")


    study = json.loads((ROOT / "scores/after-the-hammer.json").read_text())
    write_wav(files["after-the-hammer.wav"], render(study))
    write_wav(files["held-open.wav"], render(study, bare=True))
    fixed = copy.deepcopy(study)
    for state in fixed["states"]:
        for placement in state["placements"]:
            if "glide_from" in placement:
                placement["x"] = placement.pop("glide_from")
                del placement["glide_beats"]
    write_wav(files["held-node.wav"], render(fixed))
    files["held-preparations.svg"].write_text(chart(study), encoding="utf-8")


ASSETS = ("intermezzo.wav", "unprepared.wav", "preparations.svg", "performance.tsv",
          "triptych.wav", "triptych-cues.json", "after-the-hammer.wav", "held-open.wav",
          "held-node.wav", "held-preparations.svg")


def build(target):
    with export_set({name: target / name for name in ASSETS}) as files:
        render_release(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        build(parser.parse_args().directory)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Cannot export: {exc}\n")
