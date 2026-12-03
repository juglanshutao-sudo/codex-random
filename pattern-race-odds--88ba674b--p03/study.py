"""Recompute the preregistered corpus; choose a new directory to preserve earlier results."""
import argparse
import csv
import gzip
import io
import json
from tempfile import TemporaryDirectory
from collections import Counter
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path

from race import analyze, conway, summarize, trials


def generate(directory):
    words = ["".join(s) for s in product("HT", repeat=3)]
    summary = {}
    with (directory / "pairs.csv").open("w", newline="") as pairs:
        writer = None
        for idx, p in enumerate([F(1, 3), F(1, 2), F(2, 3)]):
            counts, keyed = Counter(), {}
            for a, b in permutations(words, 2):
                row = analyze(a, b, p)
                del row["states"]
                if writer is None:
                    writer = csv.DictWriter(pairs, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                keyed[a, b] = row
                counts[row["baseline"]] += 1
                if p == F(1, 2):
                    assert row["win_A"] == conway(a, b)
            for (a, b), row in keyed.items():
                assert keyed[b, a]["win_A"] + row["win_A"] == 1
                assert keyed[b, a]["mean_race_tosses"] == row["mean_race_tosses"]
            a, b = "THH", "HHH"
            seed = 880301 + idx
            observations = list(trials(a, b, p, 20000, seed, 1000))
            exact = keyed[a, b]["win_A"]
            if p == F(1, 2):
                assert exact == F(7, 8)
            name = f"trials-{p.numerator}-{p.denominator}.csv.gz"
            with (directory / name).open("wb") as binary:
                with gzip.GzipFile(fileobj=binary, mode="wb", filename="", mtime=0) as compressed:
                    with io.TextIOWrapper(compressed, encoding="ascii", newline="") as f:
                        out = csv.writer(f)
                        out.writerow(["trial", "winner_or_open", "tosses"])
                        out.writerows((i, w, t) for i, (w, t) in enumerate(observations, 1))
            sim = summarize(a, b, observations)
            summary[str(p)] = {"classes": counts, "cases": len(keyed), "pair": [a, b], "seed": seed,
                               "cap": 1000, "exact": str(exact), **sim,
                               "absolute_win_rate_error": (abs(float(exact) - sim["A_wins"]/sim["runs"])
                                                           if not sim["open"] else None)}
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def run(directory):
    if directory.exists() or directory.is_symlink():
        raise FileExistsError(f"choose a new output directory: {directory}")
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as workspace:
        stage = Path(workspace) / "results"
        stage.mkdir()
        summary = generate(stage)
        if directory.exists() or directory.is_symlink():
            raise FileExistsError(f"output path appeared during the run: {directory}")
        stage.rename(directory)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    try:
        print(json.dumps(run(parser.parse_args().output), indent=2))
    except OSError as exc:
        parser.exit(2, f"error: {exc}\n")
