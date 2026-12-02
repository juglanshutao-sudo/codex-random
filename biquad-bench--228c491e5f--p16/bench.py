"""Biquad Bench command-line entry point."""
import argparse
import json
from decimal import Decimal
from pathlib import Path
import sys

from model import analyze


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def summary(report):
    for i, sec in enumerate(report["sections"]):
        orig, fixed = sec["ideal"], sec["quantized"]
        print(f"SOS {i}   pole radius {orig['max_radius']:.9g} -> {fixed['max_radius']:.9g}"
              f"   strictly stable {orig['strictly_stable']} -> {fixed['strictly_stable']}")
        print("        coefficient codes", *sec["coeff_codes"], "  overflow", sec["coeff_overflow"])
    peak = report["peak_gain_error"]
    if peak:
        print(f"Peak sampled linear gain error {peak['absolute']:.9g} at {peak['cycles_per_sample']:.6g} cycles/sample")
    else:
        print("No resolved frequency comparison on this grid")
    events = report["events"]["state_overflow"]
    print(f"State overflow events {len(events)}   first (sample, section) {events[:6]}")
    mac_events = report["events"]["accumulator_overflow"]
    print(f"MAC overflow events {len(mac_events)}   first (sample, section, term) {mac_events[:6]}")
    if "census" in report:
        census = report["census"]
        print(f"All {census['num_histories']} output histories: {len(census['orbits'])} orbits, "
              f"longest transient {census['longest_transient']} steps")
        for orbit in census["orbits"][:8]:
            print(f"   period {orbit['period']:3d}   basin {orbit['basin_size']:5d}   "
                  f"representative {list(orbit['cycle_y_codes'][0])}")
    tail = report["tail"]
    print(f"Zero-input tail {tail['status']} after {tail['steps']} steps")
    if tail["period"] is not None:
        print(f"Cycle starts at tail offset {tail['start']}, period {tail['period']}, "
              f"output codes {tail['output_cycle_codes'][:16]}")


def main():
    parser = argparse.ArgumentParser(description="Compare ideal and finite-word DF1 cascades.")
    parser.add_argument("case", help="JSON case path, or - for standard input")
    parser.add_argument("--json", action="store_true", help="emit the complete machine-readable report")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read(1_048_577) if args.case == "-" else None
        if raw is None:
            with Path(args.case).open(encoding="utf-8") as source:
                raw = source.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError("case exceeds 1 Mi characters")
        data = json.loads(raw,parse_float=Decimal,object_pairs_hook=unique_fields)
        report = analyze(data)
    except (ValueError, OSError, RecursionError, ArithmeticError) as exc:
        parser.exit(2, f"case error: {exc}\n")
    if args.json:
        json.dump(report,sys.stdout,allow_nan=False,separators=(",",":"))
        print()
    else:
        summary(report)


if __name__ == "__main__":
    main()
