"""Validate the raw experimental matrix and recompute paired comparisons."""
import argparse
import csv
import json
import math
from fractions import Fraction
import statistics
from collections import defaultdict
from pathlib import Path

from experiment import BLOCKS, FIELDS, cells, schedule, theory


def analyze(directory, study='v1'):
    groups = defaultdict(dict)
    planned = {}
    for n, ti, tilt, q, b in cells(study):
        rates = {k: theory(n, k, q) for k in (0, 1, 2, 4, 8)}
        for block in range(BLOCKS):
            seed, methods = schedule(n, ti, b, block)
            for position, (method, k) in enumerate(methods):
                key = (n, tilt, b, block, method, n if method == "dp" else k)
                planned[key] = (q, seed, position, 1.0 if method == "dp" else rates[k])
    with (directory / "raw.csv").open() as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("raw CSV header does not match schema")
        for row in reader:
            n, b, block, k = map(int, [row["n"], row["batch"], row["block"], row["k"]])
            method, tilt = row["method"], row["tilt"]
            key = (n, tilt, b, block, method, k)
            if key not in planned:
                raise ValueError(f"line {reader.line_num}: unexpected/duplicate design cell {key}")
            q, seed, position, rate = planned.pop(key)
            if Fraction(row["q"]) != q or int(row["position"]) != position or int(row["seed"]) != seed:
                raise ValueError(f"line {reader.line_num}: q/seed/position differs from design schedule")
            col = {f: int(row[f]) for f in ("seed", "total_ns", "build_ns", "sample_ns",
                                             "attempts", "accepted", "overshoot", "weight_reject",
                                             "bits", "retained_bytes")}
            if min(col.values()) < 0 or col["build_ns"] + col["sample_ns"] != col["total_ns"]:
                raise ValueError(f"line {reader.line_num}: invalid cost or negative counter")
            if col["attempts"] != col["overshoot"] + col["weight_reject"] + b or col["accepted"] != b:
                raise ValueError(f"line {reader.line_num}: inconsistent attempt accounting")
            col["theory_p"] = float(row["theory_p"])
            if not math.isclose(col["theory_p"], rate, rel_tol=1e-12, abs_tol=0):
                raise ValueError(f"line {reader.line_num}: theoretical rate differs from design")
            groups[(n, tilt, b, method, k)][block] = col
    if planned:
        raise ValueError(f"missing {len(planned)} planned measurements")
    comparisons = []
    for (n, tilt, b, method, k), rows in groups.items():
        if method != "window":
            continue
        pair = dict(n=n, tilt=tilt, batch=b, k=k)
        for endpoint, key in (("whole", 0), ("dp", n)):
            end = groups[n, tilt, b, endpoint, key]
            assert all(rows[i]["seed"] == end[i]["seed"] for i in rows)
            diffs = [(rows[i]["total_ns"] - end[i]["total_ns"])/1000 for i in rows]
            pair.update({f"{endpoint}_delta_low_us": min(diffs),
                         f"{endpoint}_delta_median_us": statistics.median(diffs),
                         f"{endpoint}_delta_high_us": max(diffs)})
        pair["beats_both"] = pair["whole_delta_high_us"] < 0 and pair["dp_delta_high_us"] < 0
        comparisons.append(pair)
    with (directory / "paired.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, comparisons[0].keys())
        w.writeheader()
        w.writerows(comparisons)
    with (directory / "costs.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("n", "tilt", "batch", "method", "k", "median_build_us", "median_draw_batch_us",
                    "median_total_us", "median_retained_bytes", "median_bits_per_output", "observed_p", "theory_p"))
        for key, rows in groups.items():
            def med(field):
                return statistics.median(row[field] for row in rows.values())
            w.writerow((*key, med("build_ns") / 1000, med("sample_ns") / 1000, med("total_ns") / 1000,
                        med("retained_bytes"), med("bits")/key[2],
                        BLOCKS*key[2] / sum(row["attempts"] for row in rows.values()), rows[0]["theory_p"]))
    primary = [r for r in comparisons if (r["n"], r["tilt"], r["k"]) == (128, "central", 4)]
    wins = [r for r in comparisons if r["beats_both"]]
    summary = {"raw_rows": sum(len(group) for group in groups.values()), "comparisons": len(comparisons),
               "strict_primary_window": [r["batch"] for r in primary if r["beats_both"]] == [32],
               "primary": primary, "double_baseline_wins": len(wins),
               "win_counts_by_batch": {b: sum(r["batch"] == b for r in wins) for b in (1, 32, 512)}}
    if study == "large-batch":
        summary.pop("strict_primary_window")
        summary.pop("primary")
        summary["study"] = "post-hoc B=512 full grid"
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--study", choices=["v1", "large-batch"], default="v1")
    args = p.parse_args()
    try:
        print(json.dumps(analyze(args.input, args.study), indent=2))
    except (OSError, ValueError, ZeroDivisionError) as error:
        p.exit(2, f"audit failed: {error}\n")
