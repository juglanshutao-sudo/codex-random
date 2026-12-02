"""Post-hoc length-only comparison requested in research review A."""
import argparse
import json
from pathlib import Path
from statistics import mean


def compare(rows):
    if len(rows) < 2:
        raise ValueError("need at least two words")
    def stats(part):
        return {"words": len(part), "mean_letters": mean(len(r["word"]) for r in part),
                "correct": sum(r["segment"]["exact"] for r in part)}
    result = {}
    for label, key in [("confidence_high_then_low", lambda r: (-r["segment"]["p1"], r["word"])),
                       ("length_short_then_long", lambda r: (len(r["word"]), r["word"]))]:
        ordered = sorted(rows, key=key)
        mid = len(rows)//2
        result[label] = [stats(ordered[:mid]), stats(ordered[mid:])]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare([json.loads(line) for line in args.pairs.read_text().splitlines()]), indent=2))
