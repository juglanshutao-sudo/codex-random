#!/usr/bin/env python3
"""Inspect a binary sensor series or reproduce the paired experiment."""
import argparse
import json
import sys
from pathlib import Path

from model import Sequence, filter_series, metrics, probability
from study import run_study, write_csv


def bounded_integer(minimum):
    def parse(raw):
        n = int(raw)
        if n < minimum:
            raise argparse.ArgumentTypeError(f"must be at least {minimum}")
        return n
    return parse


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    study = commands.add_parser("study", help="run paired weak and pulsed experiments")
    study.add_argument("--seeds", type=bounded_integer(2), default=80)
    study.add_argument("--start-seed", type=int, default=0)
    study.add_argument("--steps", type=bounded_integer(1), default=24)
    study.add_argument("--bootstrap", type=bounded_integer(2), default=2000)
    study.add_argument("--margin", type=float, default=0.01)
    study.add_argument("--out", type=Path, required=True, help="directory for study CSV and JSON")
    inspect = commands.add_parser("inspect", help="filter a supplied JSON observation sequence")
    inspect.add_argument("input", type=Path)
    inspect.add_argument("--families", action="store_true", help="add pre-selection family mass diagnostics to trace")
    inspect.add_argument("--seed", type=int, default=0)
    inspect.add_argument("--policy", choices=("adaptive", "always"), default="adaptive")
    inspect.add_argument("--trace", type=Path, help="optional per-step CSV destination")
    for sub in (inspect, study):
        sub.add_argument("--particles", type=bounded_integer(1), default=96)
        sub.add_argument("--threshold", type=float, default=0.5, help="strict ESS/N trigger")
    args = parser.parse_args()
    try:
        probability(args.threshold, "threshold")
        if args.command == "study":
            probability(args.margin, "margin")
            summary = run_study(args.out, args.seeds, args.start_seed, args.particles, args.steps,
                                args.threshold, args.bootstrap, args.margin)
            print(json.dumps(summary, indent=2))
        else:
            if args.trace and args.trace.exists() and args.trace.samefile(args.input):
                raise ValueError("trace output and observation input refer to the same file")
            seq = Sequence.from_json(json.loads(args.input.read_text(encoding="utf-8")))
            trigger = args.threshold if args.policy == "adaptive" else None
            trace = filter_series(seq, args.seed, args.particles, trigger, args.families)
            if args.trace:
                write_csv(args.trace, trace)
            print(json.dumps(metrics(trace), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"ancestry-lens: {exc}\n")


if __name__ == "__main__":
    cli()
