"""Rebuild the original timing fixtures with deterministic independent record seeds."""
import json
from pathlib import Path
import random

from keyhand import labels

DEST = Path(__file__).resolve().parent / "examples"
CENTER = dict(dot=85, dash=132, inner=86, letter=315, word=685)
VOCAB = """A AM AN AS AT BE BY D DE E EAST GO HE I IN IS IT K ME N NEAR NO
NOW ON OR PIER R SEA SEE SO SUN T TEA TO WE WEST WET Y""".split()
TRAIN = ["EAST PIER", "WE GO WEST", "SEE SUN", "NO SEA", "IT IS WET", "AM I NEAR",
         "GO NOW", "WE SEE", "ON WEST PIER", "BE BY ME", "OR SO", "AT SEA"]
TEST = ["WE GO", "AT WEST PIER", "AM I", "GO EAST", "SEE ME", "TO SEA", "IS IT WET",
        "NO SUN", "WE SEE SEA", "ON PIER", "IT IS", "BY ME", "A", "N", "T", "E", "TEA", "AT",
        "D", "R", "WE", "GO", "I", "DE"]


def record(id_, text, seed, scale, jitter):
    rng = random.Random(seed)
    ms = [round(CENTER[k]*scale*rng.lognormvariate(0, jitter), 2) for k in labels(text)]
    return {"id":id_, "text":text, "ms":ms}


def save(name, obj):
    (DEST/name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    save("train.json", [record(f"cal-{i+1:02}", t, 300+i, 0.95+0.025*(i%5), 0.07)
                        for i, t in enumerate(TRAIN)])
    save("holdout.json", [record(f"eval-{i+1:02}", t, 500+i, 0.92+0.04*(i%5), 0.12)
                          for i, t in enumerate(TEST)])
    probe = record("practice-01", "AT", 711, 1, 0.16)
    probe.pop("text")
    save("practice.json", probe)
    (DEST/"words.txt").write_text("\n".join(sorted(VOCAB))+"\n", encoding="utf-8")
    (DEST/"edges.csv").write_text("time_ms,state\n1000,down\n1085,up\n1174,down\n1302,up\n", encoding="utf-8")
