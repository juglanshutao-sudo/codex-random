"""Recalculate supplemental timing and rank statistics from persisted evidence."""
import argparse
import csv
import gzip
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from lcs import dense


def audit(directory):
    summary = json.loads((directory / "summary.json").read_text(encoding="utf8"))
    with (directory / "pairs.csv").open(encoding="utf8") as f:
        pairs = list(csv.DictReader(f))
    with (directory / "trials.csv").open(encoding="utf8") as f:
        trials = list(csv.DictReader(f))
    with gzip.open(directory / "cases.jsonl.gz", "rt", encoding="utf8") as f:
        inputs = {obj["id"]: obj for obj in map(json.loads, f)}
    assert len(inputs) == len(pairs) == summary["cases"]
    assert len(trials) == summary["batches"] == 12 * len(pairs)
    assert sum(int(r["calls"]) for r in trials) == summary["timed_calls"]
    blocks = defaultdict(list)
    for row in trials:
        blocks[row["id"]].append(row)
    grouped = defaultdict(dict)
    for row in pairs:
        identity = row["id"]
        case = inputs[identity]
        left, right = case["left"], case["right"]
        hist_left, hist_right = Counter(left), Counter(right)
        r = sum(value * hist_right[token] for token, value in hist_left.items())
        assert r == case["R"] == int(row["R"])
        assert r == float(row["load"]) * int(row["n"])
        exact = dense(left, right)
        assert exact == int(row["oracle"])
        batches = blocks.pop(identity)
        assert len(batches) == 12
        assert all(int(b["score"]) == exact for b in batches)
        for i in range(1, 7):
            ranks = [b for b in batches if int(b["block"]) == i]
            assert sorted(int(b["rank"]) for b in ranks) == [1, 2]
            assert sorted(b["method"] for b in ranks) == ["bit", "sparse"]
        for name in ("sparse", "bit"):
            selected = [b for b in batches if b["method"] == name]
            assert sum(b["rank"] == "1" for b in selected) == 3
            times = [int(b["cpu_ns"]) / int(b["calls"]) for b in selected]
            assert float(row[name+"_ns"]) == statistics.median(times)
        ratio = float(row["sparse_ns"]) / float(row["bit_ns"])
        assert ratio == float(row["ratio"])
        group = (int(row["n"]), row["order"], float(row["load"]))
        grouped[group][row["seed"]] = ratio
    assert not blocks
    for level in summary["levels"]:
        group = level["n"], level["order"], level["load"]
        ratios = grouped.pop(group)
        assert ratios == level["seed_ratios"]
        scores = ratios.values()
        assert (min(scores), statistics.median(scores), max(scores)) == (
            level["low"], level["median"], level["high"])
    assert not grouped
    print(f"{directory}: {len(pairs)} re-solved cases, {len(trials)} batches, "
          f"{summary['timed_calls']} timed calls; every case has 3/3 first positions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+")
    for directory in parser.parse_args().directories:
        audit(directory)
