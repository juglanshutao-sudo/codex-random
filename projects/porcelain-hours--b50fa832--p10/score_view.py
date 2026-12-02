"""Build the offline score follower's data for edition 811."""
import json
from pathlib import Path

from outputs import staged
from score import SECTIONS, read_score

EDITION = Path(__file__).resolve().parent / "edition"
PITCH_CLASS = ("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")


def score_data(score):
    strikes = []
    for note in read_score(score):
        pitch = f"{PITCH_CLASS[note.midi % 12]}{note.midi // 12 - 1}"
        strikes.append([note.sec, note.bowl, pitch, note.touch, note.phrase])
    return {"sections": SECTIONS, "strikes": strikes}


def script(score):
    return "const edition = " + json.dumps(score_data(score), ensure_ascii=False, indent=None) + ";\n"


if __name__ == "__main__":
    with staged(EDITION / "811.js") as path:
        path.write_text(script(EDITION / "811.csv"), encoding="utf-8")
