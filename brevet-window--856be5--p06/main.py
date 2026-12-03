"""Brevet Window command line."""
import argparse
import sys
from pathlib import Path

from brevet import load
from workbook import duty, exports, rider, write_zip


def main():
    p = argparse.ArgumentParser(description="Create a rider card and volunteer duty sheets for a standard RUSA ACP brevet.")
    p.add_argument("event", type=Path, help="event JSON")
    p.add_argument("route", type=Path, help="ordered controls CSV")
    p.add_argument("--shifts", type=Path, help="staffed service hours CSV; omit for an unstaffed draft")
    outputs = p.add_mutually_exclusive_group(required=True)
    outputs.add_argument("--out", type=Path, help="write or atomically replace a ZIP planning packet")
    outputs.add_argument("--print", choices=("rider", "stations"), dest="paper", help="write printable UTF-8 text to stdout")
    p.add_argument("--station", help="print one station by its route ID (with --print stations)")
    args = p.parse_args()
    try:
        if args.station is not None and args.paper != "stations":
            raise ValueError("--station requires --print stations")
        event, stations = load(args.event, args.route, args.shifts)
        if args.station is not None and args.station not in {s.id for s in stations}:
            raise ValueError(f"unknown station id {args.station!r}")
        if args.out:
            if args.out.resolve() in {p.resolve() for p in (args.event, args.route, args.shifts) if p}:
                raise ValueError("output must be distinct from all inputs")
            write_zip(args.out, exports(event, stations))
            print(f"Wrote {args.out} | {len(stations)} stations | {sum(len(s.shifts) for s in stations)} shifts")
        elif args.paper == "rider":
            print(rider(event, stations), end="")
        else:
            print(duty(event, stations, args.station), end="")
    except (OSError, ValueError, OverflowError) as exc:
        p.exit(2, f"brevet-window: {exc}\n")


if __name__ == "__main__":
    main()
