#!/usr/bin/env python3
"""Counter Eclipse CLI. Units for rate, duration and dead time must agree."""
import argparse
import csv
from dataclasses import asdict
import json
import sys

from counter import dual, exposure, finite, seed_for, single, transmission
from study import run


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    subs = top.add_subparsers(dest="action", required=True)
    trace = subs.add_parser("trace", help="emit independent open and filtered timelines as CSV")
    trace.add_argument("--rate", default=1.7564312086261695, type=float, help="incident rate per unit time")
    trace.add_argument("--duration", default=10., type=float, help="total acquisition time shared by the two arms")
    trace.add_argument("--open-fraction", default=.5, type=float)
    trace.add_argument("--tau", default=1., type=float, help="dead time in the same units")
    trace.add_argument("--actual", type=float, default=.35, help="physical transmission of the filter")
    trace.add_argument("--model", choices=["prolongable", "nonprolongable"], default="prolongable")
    trace.add_argument("--seed", type=int, default=17)
    infer = subs.add_parser("infer", help="invert measured open and filtered counts")
    infer.add_argument("--open-count", type=int, required=True)
    infer.add_argument("--open-time", type=float, required=True)
    infer.add_argument("--filtered-count", type=int, required=True)
    infer.add_argument("--filtered-time", type=float, required=True)
    infer.add_argument("--tau", type=float, default=1.)
    infer.add_argument("--nominal", type=float, default=.35, help="assumed filter transmission")
    study = subs.add_parser("study", help="rerun the registered Monte Carlo design")
    study.add_argument("--out", required=True, help="results directory")
    return top


def main(argv=None):
    top = parser()
    args = top.parse_args(argv)
    try:
        if args.action == "study":
            print(json.dumps(run(args.out), indent=2))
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
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(("arm", "time", "phase", "event", "ready_after"))
            split = args.duration * args.open_fraction
            for arm, rate, length in (("open", args.rate, split),
                                      ("filtered", args.rate * args.actual, args.duration - split)):
                def emit(t, phase, event, ready):
                    writer.writerow((arm, repr(t), phase, event, repr(ready)))
                exposure(rate, args.tau, length, length, args.model, seed_for(args.seed, arm), emit)
    except ValueError as exc:
        top.error(str(exc))


if __name__ == "__main__":
    main()
