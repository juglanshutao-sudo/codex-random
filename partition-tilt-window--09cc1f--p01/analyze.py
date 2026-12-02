"""Validate the raw experimental matrix and recompute paired comparisons."""
import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from experiment import BLOCKS, METHODS, cells


def analyze(directory):
    groups = defaultdict(dict)
    planned = {(n, tilt, b, block, method, n if method == "dp" else k)
               for n, _, tilt, _, b in cells() for block in range(BLOCKS) for method, k in METHODS}
    with (directory / "raw.csv").open() as f:
        for row in csv.DictReader(f):
            n, b, block, k = map(int, [row["n"], row["batch"], row["block"], row["k"]])
            method, tilt = row["method"], row["tilt"]
            planned.remove((n, tilt, b, block, method, k))
            col = {f: int(row[f]) for f in ("seed", "total_ns", "build_ns", "sample_ns",
                                             "attempts", "accepted", "overshoot", "weight_reject",
                                             "bits", "retained_bytes")}
            assert col["build_ns"] + col["sample_ns"] == col["total_ns"]
            assert col["attempts"] == col["overshoot"] + col["weight_reject"] + b
            assert col["accepted"] == b
            col["theory_p"] = float(row["theory_p"])
            groups[(n, tilt, b, method, k)][block] = col
    assert not planned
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
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    print(json.dumps(analyze(p.parse_args().input), indent=2))
