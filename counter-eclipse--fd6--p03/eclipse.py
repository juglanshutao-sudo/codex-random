#!/usr/bin/env python3
"""Counter Eclipse CLI. Units for rate, duration and dead time must agree."""
import argparse
import csv
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
import json
import sys

from counter import dual, exposure, finite, seed_for, single, transmission
from study import HIGH, run, trial_seeds
from likelihood import design


def decimal_token(token):
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("expected a decimal number") from exc
    if not value.is_finite():
        raise argparse.ArgumentTypeError("expected a finite decimal number")
    return value


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    subs = top.add_subparsers(dest="action", required=True)
    trace = subs.add_parser("trace", help="emit independent open and filtered timelines as CSV")
    trace.add_argument("--rate", default=HIGH, type=float, help="incident rate per unit time")
    trace.add_argument("--duration", default=10., type=float, help="total acquisition time shared by the two arms")
    trace.add_argument("--open-fraction", default=.5, type=float)
    trace.add_argument("--tau", default=1., type=float, help="dead time in the same units")
    trace.add_argument("--actual", type=float, default=.35, help="physical transmission of the filter")
    trace.add_argument("--model", choices=["prolongable", "nonprolongable"], default="prolongable")
    seeds = trace.add_mutually_exclusive_group()
    seeds.add_argument("--seed", type=int, default=17)
    seeds.add_argument("--trial-index", type=int, help="replay this archived trial index at the specified rate and settings")
    infer = subs.add_parser("infer", help="invert measured open and filtered counts")
    infer.add_argument("--open-count", type=int, required=True)
    infer.add_argument("--open-time", type=decimal_token, required=True)
    infer.add_argument("--filtered-count", type=int, required=True)
    infer.add_argument("--filtered-time", type=decimal_token, required=True)
    infer.add_argument("--tau", type=float, default=1.)
    infer.add_argument("--nominal", type=decimal_token, default=Decimal(".35"), help="assumed filter transmission")
    study = subs.add_parser("study", help="rerun the registered Monte Carlo design")
    study.add_argument("--out", required=True, help="results directory")
    diagnostic = subs.add_parser("design", help="evaluate finite-time count likelihoods for the known matched pair")
    diagnostic.add_argument("--duration", default=Decimal("100"), type=decimal_token,
                            help="total elapsed time in dead-time units, up to 2000")
    diagnostic.add_argument("--transmission", default=Decimal(".35"), type=decimal_token)
    diagnostic.add_argument("--open-fraction", default=Decimal(".5"), type=decimal_token)
    return top


def main(argv=None):
    top = parser()
    args = top.parse_args(argv)
    try:
        if args.action == "study":
            print(json.dumps(run(args.out), indent=2))
        elif args.action == "design":
            print(json.dumps(design(args.duration, args.transmission, args.open_fraction), indent=2))
        elif args.action == "infer":
            results = {
                "dual": dual(args.open_count, args.open_time, args.filtered_count, args.filtered_time, args.tau, args.nominal),
                "open": single(args.open_count, args.open_time, args.tau),
                "filtered": single(args.filtered_count, args.filtered_time, args.tau, args.nominal),
            }
            print(json.dumps({k: asdict(v) for k, v in results.items()}, indent=2))
        else:
            transmission(args.actual)
            finite(args.duration, "duration")
            if not 0 < args.open_fraction < 1:
                raise ValueError("open fraction must be strictly between 0 and 1")
            finite(args.rate, "rate", zero=True)
            finite(args.tau, "dead time", zero=True)
            if args.trial_index is None:
                arm_seeds = (seed_for(args.seed, "open"), seed_for(args.seed, "filtered"))
            else:
                if args.trial_index < 0:
                    raise ValueError("trial index must be nonnegative")
                arm_seeds = trial_seeds(args.rate, args.trial_index)
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(("arm", "time", "phase", "event", "ready_after"))
            split = args.duration * args.open_fraction
            for arm, rate, length, seed in (("open", args.rate, split, arm_seeds[0]),
                                            ("filtered", args.rate * args.actual, args.duration - split, arm_seeds[1])):
                def emit(t, phase, event, ready):
                    writer.writerow((arm, repr(t), phase, event, repr(ready)))
                exposure(rate, args.tau, length, length, args.model, seed, emit)
    except ValueError as exc:
        top.error(str(exc))


if __name__ == "__main__":
    main()
