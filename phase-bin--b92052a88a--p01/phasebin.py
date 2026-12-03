#!/usr/bin/env python3
"""Inspect one instrument grid or run a reproducible population experiment."""
import argparse
import csv
import json
import os
from pathlib import Path
import tempfile
from model import analyze, validate_case
from uniform_phase import solve_uniform


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def write_csv(path, records, keys=None):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=keys or list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def read_config(path):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != {"models", "steps", "phase_intervals"}:
        raise ValueError("config needs exactly models, steps, phase_intervals")
    models, steps, n = cfg["models"], cfg["steps"], cfg["phase_intervals"]
    if not isinstance(models, list) or not 1 <= len(models) <= 12:
        raise ValueError("provide 1 to 12 models")
    for m in models:
        if not isinstance(m, dict) or "shape" not in m or set(m)-{"shape", "width"}:
            raise ValueError("each model needs shape and may specify width for mixture")
        if m["shape"] != "mixture" and "width" in m:
            raise ValueError("width applies only to mixture")
        validate_case(m["shape"], 1, 0, m.get("width", 0.15))
    if not isinstance(steps, list) or not 1 <= len(steps) <= 60:
        raise ValueError("provide 1 to 60 steps")
    for h in steps:
        validate_case("uniform", h, 0, 1)
    if type(n) is not int or not 2 <= n <= 1024:
        raise ValueError("phase_intervals must be an integer in [2, 1024]")
    if len(models)*len(steps)*(n+1) > 15000:
        raise ValueError("reduce sweep to at most 15000 cases")
    return cfg


def sweep(cfg, dest):
    rows, brackets = [], []
    boundaries, regions = [], []
    n = cfg["phase_intervals"]
    for m in cfg["models"]:
        for h in cfg["steps"]:
            if m["shape"] == "uniform":
                roots, intervals = solve_uniform(h)
                boundaries.extend(dict(step=h, **root) for root in roots)
                regions.extend(dict(step=h, **interval) for interval in intervals)
            prev = None
            for i in range(n+1):
                phase = i/n
                s, _ = analyze(m["shape"], h, phase, m.get("width", 0.15))
                s["phase"] = phase  # keep the final duplicate endpoint explicit
                rows.append(s)
                base = dict(shape=s["shape"], peak_sd=s["peak_sd"], step=h)
                if s["winner"] == "tie":
                    brackets.append(dict(**base, left=phase, right=phase, event="sampled tie"))
                elif prev and prev["winner"] not in (s["winner"], "tie"):
                    brackets.append(dict(**base, left=prev["phase"], right=phase,
                                         event=prev["winner"]+" to "+s["winner"]))
                prev = s
    save_json(dest/"config.json", cfg)
    write_csv(dest/"sweep.csv", rows)
    write_csv(dest/"crossings.csv", brackets, ["shape","peak_sd","step","left","right","event"])
    write_csv(dest/"uniform-boundaries.csv", boundaries,
              ["step","phase","before","after","type","score_at_exported_phase"])
    write_csv(dest/"uniform-regions.csv", regions,
              ["step","left","right","winner","phase_fraction"])
    counts = {who: sum(r["winner"] == who for r in rows if r["phase"] < 1)
              for who in ("raw","corrected","tie")}
    report = dict(rows=len(rows), wins_excluding_repeat_phase=counts,
                  crossing_events=len(brackets), uniform_boundary_count=len(boundaries),
                  crossing_scope={
                      "crossings.csv": "Sampled transitions and ties for all models. Same-sign endpoints can hide crossings.",
                      "uniform-boundaries.csv": "All equal-bias roots of the uniform model's piecewise quadratics on [0,1), at 70-digit working precision. Phases exported in binary64.",
                      "uniform-regions.csv": "Open-interval winners for the uniform model. Root phases have equal absolute bias. Fractions denote phase lengths.",
                      "gaussian_and_mixture": "Sampled results only; no boundary completeness claim."
                  },
                  negative_corrected=sum(
                      r["corrected_negative"] for r in rows if r["phase"] < 1),
                  max_absolute_balance_residual=max(abs(r["balance_residual"]) for r in rows))
    save_json(dest/"summary.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    case = subs.add_parser("case", help="one grid; records per-bin population moments")
    case.add_argument("--shape", choices=["gaussian","uniform","mixture"], required=True)
    case.add_argument("--step", type=float, required=True, help="grid spacing in true SDs, 0.03 to 12")
    case.add_argument("--phase", type=float, default=0.0, help="fraction of step, 0 to 1")
    case.add_argument("--width", type=float, help="component SD for mixture, 0.02 to 1 (default 0.15)")
    exp = subs.add_parser("sweep", help="compare estimators across a JSON design")
    exp.add_argument("config", type=Path)
    for p in (case, exp):
        p.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        dest = args.out
        if dest.exists():
            raise ValueError(f"output path already exists: {dest}")
        if args.action == "sweep":
            cfg = read_config(args.config)
        else:
            if args.width is not None and args.shape != "mixture":
                raise ValueError("--width applies only to mixture")
            width = 0.15 if args.width is None else args.width
            result, cells = analyze(args.shape, args.step, args.phase, width)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            stage = Path(temp)/"results"
            stage.mkdir()
            if args.action == "sweep":
                result = sweep(cfg, stage)
            else:
                write_csv(stage/"cells.csv", cells)
                save_json(stage/"summary.json", result)
            os.rename(stage, dest)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as err:
        parser.exit(2, f"phasebin: {err}\n")


if __name__ == "__main__":
    main()
