#!/usr/bin/env python3
"""Reproduce a finite torus experiment with no external dependencies."""
import argparse
import csv
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median

from algebra import census
from orbits import CAT, EPSILON, MATRICES, Setup, observe

GRIDS = range(16, 129, 8)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_cases(folder, cases):
    summaries = []
    with (folder / "trace.csv").open("w", encoding="utf-8", newline="") as out:
        sink = csv.writer(out, lineterminator="\n")
        sink.writerow(("map", "N", "t", "intersection", "entropy_bit", "counts_y_then_x"))
        for name, setup in cases:
            summary, rows = observe(setup)
            summary["map"] = name
            summaries.append(summary)
            for step, counts, overlap, entropy in rows:
                sink.writerow((name, setup.n, step, overlap, f"{entropy:.12f}", " ".join(map(str, counts))))
    write_json(folder / "cases.json", summaries)
    return summaries


def run_study(folder):
    cases = [(name, Setup(n, matrix, 4, (0, 0, n//4, n//4)))
             for n in GRIDS for name, matrix in MATRICES.items()]
    summaries = export_cases(folder, cases)
    paired = []
    for index in range(0, len(summaries), 3):
        cat, shear, identity = summaries[index:index+3]
        if identity["early_peak_bit"] != 0 or identity["order"] != 1:
            raise ArithmeticError("identity baseline failed")
        paired.append({"N": cat["N"], "cat_peak": cat["early_peak_bit"],
                       "shear_peak": shear["early_peak_bit"], "identity_peak": identity["early_peak_bit"],
                       "cat_minus_shear": cat["early_peak_bit"] - shear["early_peak_bit"],
                       "cat_threshold_t": cat["first_threshold_t"], "cat_order": cat["order"],
                       "cat_support_return": cat["support_return"]})
    hits = sum(p["cat_threshold_t"] is not None for p in paired)
    delta = median(p["cat_minus_shear"] for p in paired)
    outcome = {"conditions": len(paired), "H1_hits": hits, "H1_supported": hits >= 12,
               "H2_median_difference_bit": delta, "H2_supported": delta+EPSILON >= 0.75}
    write_json(folder / "paired.json", paired)
    write_json(folder / "outcome.json", outcome)
    return outcome


TILTED = (2,1,-1,0)


def sensitivity(folder):
    rows = []
    cases = [(name, Setup(n,matrix,4,(0,0,n//4,n//4))) for n in GRIDS
             for name,matrix in (("cat",CAT),("tilted_shear",TILTED))]
    summaries = export_cases(folder,cases)
    for i in range(0,len(summaries),2):
        cat, shear = summaries[i:i+2]
        rows.append({"N":cat["N"], "cat_peak":cat["early_peak_bit"],
                     "tilted_shear_peak":shear["early_peak_bit"],
                     "difference_bit":cat["early_peak_bit"]-shear["early_peak_bit"]})
    delta = median(row["difference_bit"] for row in rows)
    result = {"design":"post_review_orientation_sensitivity", "conditions":len(rows),
              "median_difference_bit":delta, "meets_original_0.75_bit_cutoff":delta >= 0.75}
    write_json(folder/"paired.json",rows)
    write_json(folder/"outcome.json",result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    case = commands.add_parser("case", help="trace a lattice from t=0 through its full period and t=8")
    case.add_argument("--n", type=int, default=64)
    case.add_argument("--matrix", nargs=4, type=int, default=CAT, metavar=("A", "B", "C", "D"))
    case.add_argument("--bins", type=int, default=4, help="equal bins per axis")
    case.add_argument("--block", type=int, nargs=4, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    study = commands.add_parser("study", help="run all 45 preregistered cases")
    tilt = commands.add_parser("sensitivity", help="compare the cat and a conjugate shear on the same 15 grids")
    large = commands.add_parser("census", help="algebraic orbit census without enumerating points")
    large.add_argument("--n", type=int, required=True)
    large.add_argument("--matrix", nargs=4, type=int, default=CAT, metavar=("A", "B", "C", "D"))
    for cmd in (case, study, tilt):
        cmd.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        if args.command == "census":
            print(json.dumps(census(args.n, tuple(args.matrix)), indent=2))
            return
        target = args.out
        if target.exists():
            raise ValueError(f"output path already exists: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "run"
            stage.mkdir()
            if args.command == "case":
                side = max(1, args.n // max(1, args.bins))
                setup = Setup(args.n, tuple(args.matrix), args.bins, tuple(args.block or (0, 0, side, side)))
                result = export_cases(stage, [("custom", setup)])[0]
            elif args.command == "study":
                result = run_study(stage)
            else:
                result = sensitivity(stage)
            os.rename(stage, target)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
