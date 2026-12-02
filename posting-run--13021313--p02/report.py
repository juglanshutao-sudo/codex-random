"""Summarize all observed sign transitions, including unexpected reversals."""
import argparse
import csv
from itertools import product
import re

from experiment import FORMATS, SEEDS, UNIVERSE
from collections import defaultdict
from statistics import median
from pathlib import Path


FIELDS = ("seed", "cluster_eighths", "layout", "page_ids", "codec", "id_hash",
          "total_bytes", "header_and_directory", "payload_bytes", "queries_checked",
          "uniform_p95", "anchored_p95")


def validate(cells):
    expected = set(product(SEEDS, range(9), ("original", "permuted"), (256, 1024, 4096), FORMATS))
    seen = set()
    input_hashes = {}
    for line, c in enumerate(cells, 2):
        try:
            if None in c or None in c.values():
                raise ValueError("row length does not match CSV header")
            width = int(c["page_ids"])
            key = (int(c["seed"]), int(c["cluster_eighths"]), c["layout"], width, c["codec"])
            if key not in expected:
                raise ValueError(f"unexpected factor combination {key}")
            if key in seen:
                raise ValueError(f"duplicate factor combination {key}")
            seen.add(key)
            digest = c["id_hash"]
            if not re.fullmatch("[0-9a-f]{16}", digest) or input_hashes.setdefault(key[:3], digest) != digest:
                raise ValueError(f"inconsistent input hash for {key[:3]}")
            total, header, payload, checked, uniform, anchored = (int(c[f]) for f in FIELDS[6:])
            if header != 16 + 4 * (UNIVERSE // width + 1) or total != payload + header:
                raise ValueError("inconsistent header, payload or total byte count")
            if checked != 192 or not (0 <= uniform <= payload and 0 <= anchored <= payload):
                raise ValueError("invalid query count or p95 measurements")
            if c["codec"] == "raw" and payload != UNIVERSE // 8:
                raise ValueError("incorrect raw bitmap size")
        except (ValueError, TypeError, KeyError) as e:
            raise ValueError(f"invalid measurement at CSV line {line}: {e}") from e
    missing = expected - seen
    if missing:
        raise ValueError(f"{len(missing)} required cells missing; first missing key: {min(missing)}")


def summarize(path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if sorted(reader.fieldnames or []) != sorted(FIELDS):
            raise ValueError("missing, duplicate or unexpected CSV columns")
        cells = list(reader)
    validate(cells)
    summaries = {}
    for layout in ("original", "permuted"):
        for width in (256, 1024, 4096):
            groups = defaultdict(dict)
            for c in cells:
                if c["layout"] == layout and int(c["page_ids"]) == width:
                    groups[(int(c["seed"]), int(c["cluster_eighths"]))][c["codec"]] = c
            observations = {}
            for seed in sorted(set(s for s, _ in groups)):
                signs = []
                for k in range(9):
                    pair = groups[seed, k]
                    diff = int(pair["fill"]["total_bytes"]) - int(pair["gap"]["total_bytes"])
                    signs.append("+" if diff > 0 else "-" if diff < 0 else "0")
                observations[seed] = "".join(signs)
            summaries[layout, width] = observations
            print(layout, width, " ".join(f"{s}={row}" for s, row in observations.items()))
    print("\n+ means gap smaller, - means fill smaller, 0 means equal.")
    result = summaries["original", 1024]
    supported = all(s.startswith("+") and s.endswith("-") for s in result.values())
    print(f"Primary endpoint reversal on each seed: {supported}")
    print("cell rows", len(cells), "verified short queries", sum(int(c["queries_checked"]) for c in cells))
    print("\nPrimary medians across seeds, serialized bytes / uniform p95 / anchored p95")
    for k in range(9):
        line = []
        for codec in ("gap", "fill", "raw"):
            subset = [c for c in cells if c["layout"] == "original" and int(c["page_ids"]) == 1024
                      and c["codec"] == codec and int(c["cluster_eighths"]) == k]
            values = [median(int(c[key]) for c in subset) for key in
                      ("total_bytes", "uniform_p95", "anchored_p95")]
            line.append(f"{codec}=" + "/".join(str(v) for v in values))
        print(k, *line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=Path("evidence/cells.csv"))
    try:
        summarize(parser.parse_args().csv)
    except (OSError, ValueError) as e:
        parser.exit(2, f"report: {e}\n")
