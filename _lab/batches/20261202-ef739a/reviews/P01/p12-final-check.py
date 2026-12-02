"""Run from the P01 directory with the trial directory as argument."""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median
import sys

root = Path(sys.argv[1])
first = Counter()
durations = defaultdict(list)
labels = {r["id"]: r for r in csv.DictReader((root/"pairs.csv").open())}
trials = list(csv.DictReader((root/"trials.csv").open()))
for row in trials:
    key = row["id"], row["method"]
    durations[key].append(int(row["cpu_ns"])/int(row["calls"]))
    if row["rank"] == "1":
        first[key] += 1
assert len(first) == len(labels)*2 and set(first.values()) == {3}
summary = json.loads((root/"summary.json").read_text())
levels = {(r["n"],r["order"],r["load"]):r for r in summary["levels"]}
for key, row in labels.items():
    ratio = median(durations[key,"sparse"])/median(durations[key,"bit"])
    level = levels[int(row["n"]),row["order"],float(row["load"])]
    assert ratio == level["seed_ratios"][row["seed"]]
print(len(labels), "inputs,", len(trials), "batch observations; 3/3 first positions, every seed ratio matches")
