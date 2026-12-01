"""Reproduce all held-out rows and examples in a chosen output directory."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
from statistics import mean, stdev
from math import sqrt
from panel import analyze, simulate


def generate(output):
    output.mkdir(parents=True, exist_ok=True)
    rows, summary, examples = [], [], {}
    for sizes in ((4, 4, 4, 4), (13, 1, 1, 1)):
        for regime in ("independent", "shared"):
            cell = f"{'-'.join(map(str, sizes))}_{regime}"
            deltas, cell_rows = [], []
            for seed in range(17000, 17120):
                profile = simulate(seed, sizes, regime)
                scores = analyze(profile)
                row = {"cell": cell, "seed": seed, "truth": "".join(profile["truth"])}
                for mode, data in scores.items():
                    row.update({f"{mode}_credit": data["credit"], f"{mode}_winners": "".join(data["winners"]),
                                f"{mode}_witness": "".join(data["witness"]),
                                f"{mode}_distance": data["witness_distance"],
                                f"{mode}_optimal_count": data["optimal_orders"],
                                f"{mode}_min_distance": data["optimal_truth_distance_range"][0],
                                f"{mode}_max_distance": data["optimal_truth_distance_range"][1]})
                delta = Fraction(row["group_credit"]) - Fraction(row["ballot_credit"])
                if sizes[0] == sizes[1] and (scores["group"]["winners"] != scores["ballot"]["winners"]
                                              or row["group_witness"] != row["ballot_witness"]):
                    raise AssertionError("equal-size control differs")
                sign = "gain" if delta > 0 else "loss"
                if delta and f"{cell}_{sign}" not in examples:
                    examples[f"{cell}_{sign}"] = dict(seed=seed, profile=profile, scores=scores)
                row["delta"] = str(delta)
                deltas.append(float(delta))
                cell_rows.append(row)
            rows.extend(cell_rows)
            item = dict(cell=cell, n=len(deltas), delta=round(mean(deltas), 6),
                        paired_se=round(stdev(deltas) / sqrt(len(deltas)), 6),
                        gains=sum(d > 0 for d in deltas), losses=sum(d < 0 for d in deltas))
            for mode in ("ballot", "group"):
                item[f"{mode}_credit"] = round(float(mean(Fraction(r[f"{mode}_credit"]) for r in cell_rows)), 6)
                for end in ("min", "max"):
                    key = f"{mode}_{end}_distance"
                    item[key] = round(mean(r[key] for r in cell_rows), 6)
                item[f"{mode}_ties"] = sum(len(r[f"{mode}_winners"]) > 1 for r in cell_rows)
                item[f"{mode}_distance"] = round(mean(r[f"{mode}_distance"] for r in cell_rows), 6)
            summary.append(item)
    with (output / "trials.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name, data in (("summary", summary), ("counterexamples", examples)):
        (output / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(generate(args.output), indent=2))
