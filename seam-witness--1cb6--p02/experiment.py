#!/usr/bin/env python3
"""Rebuild the frozen seam experiment and its evidence."""
import argparse
import csv
import json
from pathlib import Path

from figure import montage
from seam import FAMILIES, METHODS, carve, fixture, metrics


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    table, trace, examples = [], {}, []
    for family, phase in [(family, phase) for family in FAMILIES for phase in range(4)] + [("stroke", 0)]:
        image, mask = fixture(family, phase)
        count = 1 if family == "stroke" else 8
        pair = []
        for method in METHODS:
            result = carve(image, method, count)
            record = dict(family=family, phase=phase, method=method, removed=count, **metrics(result, mask))
            table.append(record)
            trace[f"{family}/{phase}/{method}"] = dict(original_x_by_removal=result.seams,
                                                        immediate_costs=result.costs)
            pair.append((result.image, record))
        if phase == 0:
            examples.append((family, image, pair))

    comparisons = []
    for backward, forward in zip(table[0:-2:2], table[1:-2:2]):
        comparisons.append(dict(family=backward["family"], phase=backward["phase"],
                                backward=backward["new_contrast"], forward=forward["new_contrast"]))
    totals = {method: sum(row[method] for row in comparisons) for method in METHODS}
    ratio = totals["forward"] / totals["backward"] if totals["backward"] else None
    witness = {row["method"]: row["feature_survival"] for row in table[-2:]}
    summary = dict(n_primary=len(comparisons), pooled_contrast=totals, pooled_ratio=ratio,
                   threshold_ratio=0.8, threshold_met=ratio is not None and ratio <= 0.8,
                   strictly_lower=sum(row["forward"] < row["backward"] for row in comparisons),
                   tied=sum(row["forward"] == row["backward"] for row in comparisons),
                   paired_totals=comparisons, witness_survival=witness,
                   witness_met=witness == {"backward": 1.0, "forward": 0.0})
    with (out / "measurements.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    (out / "seams.json").write_text(json.dumps(trace, separators=(",", ":")) + "\n", encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out / "comparison.svg").write_text(montage(examples, summary), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "evidence",
                        help="write deterministic figure, CSV and JSON files here")
    summary = run(parser.parse_args().out)
    print("12 textures, eight removals each")
    for method, total in summary["pooled_contrast"].items():
        print(f"  {method:<9} total contrast {total}")
    print(f'  ratio     {summary["pooled_ratio"]:.4f} (target ≤ 0.8000)')
    print(f'  forward lower in {summary["strictly_lower"]} of {summary["n_primary"]}')
    print("Single-stroke witness")
    for method, fraction in summary["witness_survival"].items():
        print(f"  {method:<9} retained {fraction:.0%}")


if __name__ == "__main__":
    main()
