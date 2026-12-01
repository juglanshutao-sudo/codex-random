"""Command-line entry point. python run.py --help"""
import argparse
import csv
import gzip
import io
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from statistics import fmean, pstdev
from tempfile import TemporaryDirectory

from experiment import Case, DRIFTS, LENGTH, METHODS, NOISES, SEEDS, SIGNALS, acquire, align, cases, measure


@contextmanager
def compressed_text(path):
    # Exact data rows with deterministic gzip metadata.
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as archive:
            with io.TextIOWrapper(archive, encoding="utf-8", newline="") as text:
                yield text


def save_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(measures):
    groups = defaultdict(list)
    for record in measures:
        group = tuple(record[k] for k in ("signal", "drift", "noise", "method"))
        groups[group].append(record)
    summary = []
    for (signal, drift, noise, method), rows in groups.items():
        summary.append({"signal":signal, "drift":drift, "noise":noise, "method":method,
                        "trials":len(rows), "mean_mae":fmean(x["mae"] for x in rows),
                        "sd_mae":pstdev(x["mae"] for x in rows),
                        "mean_cells":fmean(x["cells"] for x in rows),
                        "mean_lower_bound":fmean(x["mae_lower_bound"] for x in rows)})
    return summary


def decisions(measures):
    paired = []
    for label, drift, noise in (("H1",6,.12), ("H2",18,0)):
        subset = { (x["seed"], x["method"]):x for x in measures
                  if (x["signal"], x["drift"], x["noise"]) == ("chirp",drift,noise) }
        for seed in SEEDS:
            b, f, l = (subset[seed,method] for method in ("r8","full","linear"))
            paired.append({"hypothesis":label, "seed":seed, "r8_minus_full": b["mae"]-f["mae"],
                           "r8_minus_linear": b["mae"]-l["mae"], "r8_mae":b["mae"],
                           "linear_mae":l["mae"], "full_mae":f["mae"],
                           "cells_fraction":b["cells"]/f["cells"]})
    h1, h2 = ([r for r in paired if r["hypothesis"] == label] for label in ("H1","H2"))
    def avg(rows, name):
        return fmean(r[name] for r in rows)
    gain = 1 - avg(h1, "r8_mae")/avg(h1, "linear_mae")
    gap = avg(h1, "r8_minus_full")
    work = avg(h1, "cells_fraction")
    gap2 = avg(h2, "r8_minus_full")
    return paired, {"H1":{"fraction_mae_reduction_vs_linear":gain, "mae_gap_vs_full":gap,
                          "cell_fraction_vs_full":work, "supported":gain>=.3 and gap<=.5 and work<=.20},
                    "H2":{"mae_gap_vs_full":gap2, "supported":gap2>=1}}


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    measures = []
    # Publish completed individual files, preserving unrelated files in the output directory.
    with TemporaryDirectory(dir=out) as work:
        stage = Path(work)
        with compressed_text(stage/"sensors.csv.gz") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["signal","drift","noise","seed","direction","j","reference","query","truth"])
            for case in cases():
                reference, query, truth = acquire(case)
                metadata = asdict(case) | {"direction":case.direction}
                for j, (x,y,g) in enumerate(zip(reference,query,truth)):
                    writer.writerow([*metadata.values(),j,x,y,g])
                for method in METHODS:
                    result = align(reference, query, method)
                    measures.append(metadata | measure(result, truth, method))
        summary = summarize(measures)
        paired, verdict = decisions(measures)
        save_table(stage/"trials.csv", measures)
        save_table(stage/"summary.csv", summary)
        save_table(stage/"paired.csv", paired)
        blob = json.dumps(verdict, indent=2) + "\n"
        (stage/"decisions.json").write_text(blob, encoding="utf-8")
        for path in sorted(stage.iterdir()):
            os.replace(path, out/path.name)
    print(f"{len(measures)//len(METHODS)} cases, {len(measures)} method trials; results in {out}")
    print(blob, end="")


def inspect(case, method, out):
    reference, query, truth = acquire(case)
    result = align(reference, query, method)
    metrics = measure(result, truth, method)
    estimates = result.reference_times(LENGTH)
    print(json.dumps(asdict(case) | {"direction":case.direction} | metrics, indent=2))
    if out:
        spans = defaultdict(list)
        for i, j in result.path:
            spans[j].append(i)
        rows = [{"j":j, "reference":reference[j], "query":query[j], "truth":g,
                 "estimate":estimates[j], "first_matched_i":spans[j][0],
                 "last_matched_i":spans[j][-1], "abs_error":abs(g-estimates[j])}
                for j,g in enumerate(truth)]
        out.parent.mkdir(parents=True, exist_ok=True)
        save_table(out, rows)


def main():
    parser = argparse.ArgumentParser(description="Reproduce a controlled synthetic time-alignment experiment.")
    sub = parser.add_subparsers(dest="action", required=True)
    grid = sub.add_parser("grid", help="run the complete preregistered grid")
    grid.add_argument("--out", type=Path, required=True, help="output directory")
    trace = sub.add_parser("trace", help="inspect one path; all times measured in reference samples")
    trace.add_argument("--signal", choices=(*SIGNALS,"flat"), default="chirp")
    trace.add_argument("--drift", type=int, choices=DRIFTS, default=6)
    trace.add_argument("--noise", type=float, choices=NOISES, default=.12)
    trace.add_argument("--seed", type=int, choices=SEEDS, default=0)
    trace.add_argument("--method", choices=METHODS, default="r8")
    trace.add_argument("--out", type=Path, help="write per-query estimates and full matched spans as CSV")
    args = parser.parse_args()
    if args.action == "grid":
        experiment(args.out)
    else:
        inspect(Case(args.signal,args.drift,args.noise,args.seed), args.method,args.out)


if __name__ == "__main__":
    main()
