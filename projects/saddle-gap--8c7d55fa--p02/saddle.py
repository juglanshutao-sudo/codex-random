#!/usr/bin/env python3
"""An offline experiment measuring chart and event error in a near-upright pendulum."""
import argparse
import csv
import sys

from physics import CHARTS, measure, period

EXPONENTS = (1, 3, 6, 9, 12, 14, 16)
DENOMINATORS = (8, 16, 32, 64, 128, 256)


def observations(gap, step, horizon):
    for chart in CHARTS:
        r = measure(gap, step, chart, horizon)
        target = period(gap)
        represented = period(r.release)
        for name in ("endpoint", "hermite"):
            estimated = getattr(r, name)
            yield {
                "gap_rad": gap, "step": step, "horizon": horizon, "chart": chart,
                "event": name, "status": r.status, "initial_position_rad": r.initial_position,
                "release_gap_rad": r.release, "target_period": target,
                "represented_period": represented, "estimated_period": estimated,
                "abs_error": abs(estimated - target) if estimated is not None else None,
                "rel_error": abs(estimated - target)/target if estimated is not None else None,
                "input_bias": represented - target,
                "march_and_hermite_bias": r.hermite - represented if r.hermite is not None else None,
                "event_bias": estimated - r.hermite if estimated is not None else None,
                "steps": r.steps, "force_calls": 4*r.steps, "stalled_steps": r.stalled_steps,
                "first_motion_step": r.first_motion_step,
            }


def sweep():
    for exponent in EXPONENTS:
        for denom in DENOMINATORS:
            yield from observations(10.0 ** -exponent, 1/denom, 128.0)


def write_csv(rows, stream):
    rows = iter(rows)
    first = next(rows)
    writer = csv.DictWriter(stream, fieldnames=first.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)


def display(rows):
    rows = list(rows)
    print(f"Requested gap {rows[0]['gap_rad']:.12g} rad; period unit sqrt(L/g)")
    print(f"Reference period {rows[0]['target_period']:.14g}")
    print("Chart        Event       Period         Relative error   Steps    Stalls  Status")
    for r in rows:
        estimate = r["estimated_period"]
        t = "—" if estimate is None else f"{estimate:.9f}"
        err = "—" if estimate is None else f"{r['rel_error']:.5g}"
        print(f"{r['chart']:12} {r['event']:8} {t:>15} {err:>13} {r['steps']:7} "
              f"{r['stalled_steps']:9}  {r['status']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    case = commands.add_parser("case", help="compare charts and event measurements")
    case.add_argument("--gap", type=float, default=1e-14, help="release gap below the upright (rad)")
    case.add_argument("--step", type=float, default=1/256, help="dimensionless RK4 step")
    case.add_argument("--horizon", type=float, default=128.0, help="maximum time until first crossing")
    case.add_argument("--csv", action="store_true", help="print a full machine-readable observation table")
    commands.add_parser("sweep", help="emit CSV for every preregistered cell")
    args = parser.parse_args()
    try:
        if args.command == "sweep":
            write_csv(sweep(), sys.stdout)
        else:
            rows = observations(args.gap, args.step, args.horizon)
            if args.csv:
                write_csv(rows, sys.stdout)
            else:
                display(rows)
    except (ValueError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
