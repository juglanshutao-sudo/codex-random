"""Rebuild the released pair, solo triptych, and chart from the performance score."""
import argparse
import copy
import csv
import json
from pathlib import Path

import numpy as np

from intermezzo import RATE, chart, pitch, render, write_wav

ROOT = Path(__file__).resolve().parent


def phrase_score(score, number):
    """Extract the common upper-voice theme from the opening five beats."""
    phrase = copy.deepcopy(score)
    phrase["notes"] = [r for r in score["notes"] if r[0] < 5 and r[1][-1] in ("4", "5")]
    phrase["states"] = [copy.deepcopy(score["states"][number])]
    phrase["states"][0]["beat"] = 0
    return phrase


def build(target):
    target.mkdir(parents=True, exist_ok=True)
    score = json.loads((ROOT/"scores/intermezzo.json").read_text())
    write_wav(target/"intermezzo.wav", render(score))
    write_wav(target/"unprepared.wav", render(score, bare=True))
    (target/"preparations.svg").write_text(chart(score))
    with (target/"performance.tsv").open("w", newline="") as out:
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
    write_wav(target/"triptych.wav", np.concatenate(blocks))
    (target/"triptych-cues.json").write_text(json.dumps(cues, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
