"""Regenerate the fixed Freefield panel into a new directory."""
import argparse
import csv
import gzip
import io
import os
import tempfile
from pathlib import Path

from freefield import FAMILIES, POLICIES, Request, generate, replay, summarize


def save_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_study(out):
    pairs = []
    strata = []
    with io.StringIO(newline="") as streams:
        writer = csv.writer(streams, lineterminator="\n")
        writer.writerow(("family", "seed", *Request._fields))
        for family in FAMILIES:
            traces = [generate(family, seed, 320) for seed in range(64)]
            for seed, trace in enumerate(traces):
                writer.writerows((family, seed, *r) for r in trace)
            for capacity in (64, 96, 128):
                block = []
                for seed, trace in enumerate(traces):
                    row = dict(family=family, arena=capacity, seed=seed, offered=len(trace))
                    for policy in POLICIES:
                        result = summarize(replay(trace, capacity, policy))
                        for metric in ("fragmentation", "capacity", "rejected", "accepted_units"):
                            row[f"{policy}_{metric}"] = result[metric]
                    difference = row["best_fragmentation"] - row["first_fragmentation"]
                    row["delta_per_1000"] = difference * 1000 / len(trace)
                    block.append(row)
                pairs.extend(block)
                offered = sum(row["offered"] for row in block)
                summary = dict(family=family, arena=capacity, trace_pairs=len(block), offered=offered)
                for field in block[0]:
                    if field.startswith(("first_", "best_")):
                        summary[field] = sum(row[field] for row in block)
                deltas = [row["delta_per_1000"] for row in block]
                summary.update(mean_delta_per_1000=sum(deltas) / len(block),
                               lower=sum(x < 0 for x in deltas), tied=deltas.count(0),
                               higher=sum(x > 0 for x in deltas))
                strata.append(summary)
        with (out / "traces.csv.gz").open("wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as archive:
                archive.write(streams.getvalue().encode("utf-8"))
    save_rows(out / "pairs.csv", pairs)
    save_rows(out / "strata.csv", strata)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory; parent must exist")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new directory")
    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            staging = Path(tmp) / "panel"
            staging.mkdir()
            run_study(staging)
            os.rename(staging, args.output)
    except OSError as error:
        parser.exit(2, f"study: {error}\n")


if __name__ == "__main__":
    main()
