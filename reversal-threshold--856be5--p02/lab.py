#!/usr/bin/env python3
"""Bounded 2-down/1-up threshold lab."""
import argparse
import json
from pathlib import Path

from experiment import run_study, run_trace
from staircase import Design


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    trace = sub.add_parser("trace", help="simulate one staircase, export trials and likelihood profile")
    for key, val in vars(Design()).items():
        trace.add_argument("--"+key, type=type(val), default=val, help=f"default {val}")
    trace.add_argument("--fit-slope", type=float, help="analysis slope, defaults to generating slope")
    trace.add_argument("--seed", type=int, default=20261202)
    study = sub.add_parser("study", help="run the paired simulation described by a JSON design")
    study.add_argument("--config", type=Path, default=Path(__file__).with_name("study.json"))
    for cmd in (trace, study):
        cmd.add_argument("--out", type=Path, required=True, help="directory for data and figure")
        cmd.add_argument("--no-plot", action="store_true", help="skip the PNG (NumPy alone suffices)")
    args = p.parse_args()
    try:
        if args.command == "trace":
            d = Design(**{key:getattr(args,key) for key in vars(Design())})
            fit = d.slope if args.fit_slope is None else args.fit_slope
            result, trials, grid, profile = run_trace(d, fit, args.seed, args.out)
            if not args.no_plot:
                from figures import trace_figure
                trace_figure(d, result, trials, grid, profile, args.out/"trajectory.png")
            else:
                (args.out/"trajectory.png").unlink(missing_ok=True)
            print(json.dumps(result, indent=2))
        else:
            config = json.loads(args.config.read_text())
            table = run_study(config, args.out)
            if not args.no_plot:
                from figures import study_figure
                study_figure(table, args.out/"errors.png")
            else:
                (args.out/"errors.png").unlink(missing_ok=True)
            print(f"{len(table)} comparisons written to {args.out}")
    except (ValueError, TypeError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
