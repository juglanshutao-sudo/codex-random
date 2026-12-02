"""Regenerate the exact experiment files and exhaustive balanced six-card comparison."""
import csv
import io
import json
from contextlib import redirect_stdout
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from riffle import display, experiment


def main():
    project = Path(__file__).resolve().parent
    output = project / "examples"
    for deck in ("RRBB", "RRRBBB", "RBRBRB", "RRRRBBBB", "RRRR"):
        run = experiment(deck, rounds=6)
        buf = io.StringIO()
        with redirect_stdout(buf):
            display(run)
        (output / (deck+".txt")).write_text(buf.getvalue())
        if deck in ("RRBB", "RRRBBB"):
            (output / (deck+".json")).write_text(json.dumps(run, ensure_ascii=False, indent=2)+"\n")
    with (project / "evidence/rule-reversal.tsv").open("w") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["deck","k","tolerance","block_tv","round_tv","first_block","first_round"])
        for deck in ("RRBB", "RBRB"):
            run = experiment(deck, rounds=4, tolerance=Fraction(1,5))
            first = run["first_at_or_below"]
            for row in run["rounds"]:
                writer.writerow([deck,row["k"],run["tolerance"],row["layers"]["hands_block"]["tv"],
                                 row["layers"]["hands_round"]["tv"],first["hands_block"],first["hands_round"]])
    with (project / "evidence/six-card-sweep.tsv").open("w") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["deck","k","labeled_tv","color_tv","block_tv","round_tv","first_block","first_round"])
        for red in combinations(range(6),3):
            deck = "".join("R" if i in red else "B" for i in range(6))
            run = experiment(deck, rounds=6, tolerance=Fraction(1,10))
            first = run["first_at_or_below"]
            for row in run["rounds"]:
                writer.writerow([deck,row["k"],*(s["tv"] for s in row["layers"].values()),
                                 first["hands_block"],first["hands_round"]])


if __name__ == "__main__":
    main()
