"""Reproduce the registered parameter sweeps and write their unrounded results."""
import argparse
import csv
import json
import math
from pathlib import Path
import platform
import sys

from ledger import Case, Grid, experiment


def designs():
    alphas = (0.0, 0.25, 0.5, 0.75, 0.9, 0.99)
    for side in ("right", "left"):
        for a in alphas:
            yield f"alpha-{side}-{a}", Case(f"{side}-power", alpha=a), Grid(levels=11, budget=8193)
    for family in ("constant", "polynomial", "left-log", "right-log"):
        yield f"control-{family}", Case(family), Grid(levels=9)
    for a in (0.5, 0.9, 0.99):
        for cutoff in (2, 3, 4, 5, 6):
            # At each level this matches step sizes across different cutoffs.
            yield (f"tail-{a}-{cutoff}", Case(alpha=a),
                   Grid(cutoff=cutoff, initial=2*cutoff, levels=7, budget=2000))
    for width in (1e-2, 1e-5, 1e-12):
        yield f"peak-{width}", Case("peak", width=width), Grid(levels=11, budget=8193, tol=1e-8)
    for budget in (8, 33, 257, 2049):
        yield f"budget-{budget}", Case(), Grid(levels=12, budget=budget)


def run(outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                    float_mantissa_bits=sys.float_info.mant_dig, cases=[])
    with (outdir/"layers.csv").open("w", encoding="utf-8", newline="") as raw:
        writer = None
        for label, case, grid in designs():
            result = experiment(case, grid)
            summary = {k: result[k] for k in ("case", "grid", "reference", "status")}
            summary["id"] = label
            if writer is None:
                writer = csv.DictWriter(raw, fieldnames=["id", *result["rows"][0]])
                writer.writeheader()
            for row in result["rows"]:
                writer.writerow(dict(id=label, **row))
            # Pair by level, not by coincident index in two unequal records.
            rounded = {r["level"]: r for r in result["rows"] if r["method"] == "rounded"}
            matched = [r for r in result["rows"] if r["method"] == "distance" and r["level"] in rounded]
            if matched:
                row = matched[-1]
                other = rounded[row["level"]]
                summary["last_common"] = dict(level=row["level"], step=row["step"],
                    tail_mass=row["tail_mass"], rounded_error=other["abs_error"],
                    distance_error=row["abs_error"], rounded=other["skipped"],
                    gain_with_ulp_floor=other["abs_error"]/max(row["abs_error"], math.ulp(result["reference"])))
            manifest["cases"].append(summary)
    (outdir/"study.json").write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n",encoding="utf-8")
    print(f"{len(manifest['cases'])} experiments; {outdir/'layers.csv'}; {outdir/'study.json'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="复现镜像、收敛、截尾、预算和漏峰实验")
    parser.add_argument("--outdir", type=Path, default=Path("evidence"))
    run(parser.parse_args().outdir)
