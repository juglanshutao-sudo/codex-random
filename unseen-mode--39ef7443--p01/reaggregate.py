"""Rebuild a run's summary and paired CSVs from the archived per-trial records."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from report import summarize, write_csv
from study import Cell


def load_archive(folder):
    config = json.loads((folder / "run.json").read_text())
    # Preserve the number representation emitted by run.py (e.g. 0 versus 0.0).
    with (folder / "cells.csv").open(newline="") as fp:
        cells = [Cell(int(r["id"]), r["label"], json.loads(r["d"]), json.loads(r["p"]),
                      json.loads(r["q"]), int(r["n"]), json.loads(r["mu"]), json.loads(r["sd"]))
                 for r in csv.DictReader(fp)]
    with gzip.open(folder / "trials.csv.gz", "rt", newline="") as fp:
        records = list(csv.DictReader(fp))
    return cells, records, config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output already exists: {args.out}")
    try:
        cells, records, config = load_archive(args.input)
        summary, paired = summarize(cells, records, config["defense"], config["reps"])
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as tmp:
            out = Path(tmp) / "result"
            out.mkdir()
            write_csv(out / "summary.csv", summary)
            write_csv(out / "paired.csv", paired)
            out.rename(args.out)
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))
    print(f"Verified {len(records)} unique trial-arm records. Rebuilt {len(paired)} paired comparisons.")


if __name__ == "__main__":
    main()
