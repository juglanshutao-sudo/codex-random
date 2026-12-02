"""Post-review controls and external timestamp case; preserves the original experiment."""
import argparse
import csv
from datetime import datetime, timezone
from itertools import accumulate
from pathlib import Path

from experiment import measure, sequence, write_csv
from rill import encode


def catalog(path):
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    stamps = []
    for row in rows:
        dt = datetime.fromisoformat(row["time"].replace("Z", "+00:00")) - epoch
        stamps.append(dt.days * 86_400_000 + dt.seconds * 1000 + dt.microseconds // 1000)
    if len({r["id"] for r in rows}) != len(rows) or stamps != sorted(stamps):
        raise ValueError("catalog must contain distinct IDs in chronological order")
    return stamps


def compare(stamps, scenario, seed):
    rows = []
    for codec in ("leb", "rice", "hybrid"):
        row = measure(stamps, scenario, seed, codec, 32)
        # The recorded tag count includes both Rice and escaped blocks.
        _, budget = encode(stamps, codec, 32)
        row["escaped_blocks"] = budget.escaped_blocks
        rows.append(row)
    base, rice, hybrid = (row["file_bytes"] for row in rows)
    assert hybrid <= min(rice, base + 2 + (len(stamps) - 1 + 31) // 32)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    opt = p.parse_args()
    opt.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in range(16):
        src = sequence("outage", seed)
        gaps = [b - a for a, b in zip(src, src[1:])]
        ordered = sorted(gaps, key=lambda d: d >= 2**25)
        for name, order in (("spaced", gaps), ("clustered", ordered)):
            stamps = list(accumulate(order, initial=src[0]))
            assert sorted(order) == sorted(gaps) and stamps[-1] == src[-1]
            rows.extend(compare(stamps, name, seed))
    stamps = catalog(Path(__file__).parent / "data" / "usgs-20240101.csv")
    for label, values in (("usgs_ms", stamps), ("usgs_us", [s * 1000 for s in stamps]),
                          ("usgs_s_floor", [s // 1000 for s in stamps])):
        rows.extend(compare(values, label, "catalog"))
    write_csv(opt.out / "followup.csv", rows)


if __name__ == "__main__":
    main()
