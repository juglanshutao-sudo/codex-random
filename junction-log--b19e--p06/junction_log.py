#!/usr/bin/env python3
"""Convert raw Type K logger voltages with a measured reference-junction temperature."""

import argparse
from collections import Counter
import csv
import json
import math
import os
import re
from pathlib import Path
import sys
import tempfile

from type_k import MAX_C, MIN_C, emf_mv, inverse_c

RAW = ("measured_mv", "cold_c")
AUDIT = ("cold_emf_mv", "compensated_mv", "hot_c", "anchor_delta_c", "status", "detail")


def finite_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("expected a finite number")
    return value


def tolerance(value):
    try:
        result = finite_number(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected a finite tolerance in °C") from error
    if result < 0:
        raise argparse.ArgumentTypeError("tolerance must be nonnegative")
    return result


def nonnegative_bound(text):
    try:
        value = finite_number(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected a finite error bound") from error
    if value < 0:
        raise argparse.ArgumentTypeError("error bound must be nonnegative")
    return value


def evaluate(measured, cold, anchor=None, tolerance_c=None):
    """Return numeric intermediates available up to the first unusable input."""
    audit = dict.fromkeys(AUDIT)
    audit.update(status="ok", detail="")

    def flag(code, message):
        audit.update(status=code, detail=message)
        return audit

    try:
        cold_c = finite_number(cold)
    except ValueError:
        return flag("invalid_cold", "cold_c requires a finite number in °C")
    try:
        audit["cold_emf_mv"] = emf_mv(cold_c)
    except ValueError as error:
        return flag("cold_out_of_range", str(error))
    try:
        measured_mv = finite_number(measured)
    except ValueError:
        return flag("invalid_voltage", "measured_mv requires a finite differential in mV")
    total = measured_mv + audit["cold_emf_mv"]
    audit["compensated_mv"] = total
    try:
        audit["hot_c"] = inverse_c(total) if measured_mv else cold_c
    except ValueError as error:
        return flag("emf_out_of_range", str(error))

    if anchor is not None and str(anchor).strip():
        try:
            anchor_c = finite_number(anchor)
        except ValueError:
            return flag("invalid_anchor", "anchor_c must be blank or a finite temperature")
        if not MIN_C <= anchor_c <= MAX_C:
            return flag("invalid_anchor", "anchor_c outside the Type K domain")
        delta = audit["hot_c"] - anchor_c
        audit["anchor_delta_c"] = delta
        if tolerance_c is not None and abs(delta) > tolerance_c:
            return flag("anchor_mismatch", f"absolute residual exceeds {tolerance_c:g} °C")
    return audit


def check_schema(names, tolerance_c):
    if not names or any(not name.strip() for name in names):
        raise ValueError("CSV requires a header with nonempty field names")
    if len(set(names)) != len(names):
        raise ValueError("duplicate CSV field names")
    missing = set(RAW).difference(names)
    collision = set(AUDIT).intersection(names)
    if missing:
        raise ValueError("missing required fields: " + ", ".join(sorted(missing)))
    if collision:
        raise ValueError("generated fields already exist: " + ", ".join(sorted(collision)))
    if tolerance_c is not None and "anchor_c" not in names:
        raise ValueError("--tolerance-c requires an anchor_c column")


def convert(source, target, tolerance_c):
    if target.exists() and source.samefile(target):
        raise ValueError("input and output refer to the same file")
    counts = Counter()
    pending = None
    try:
        with source.open(encoding="utf-8-sig", newline="") as raw:
            reader = csv.reader(raw, strict=True)
            try:
                names = next(reader, None)
                check_schema(names, tolerance_c)
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", newline="", dir=target.parent,
                    prefix=".junction-", delete=False,
                ) as output:
                    pending = Path(output.name)
                    writer = csv.writer(output)
                    writer.writerow([*names, *AUDIT])
                    for record in reader:
                        if not record:
                            continue
                        if len(record) != len(names):
                            raise ValueError(f"line {reader.line_num}: expected {len(names)} fields, got {len(record)}")
                        row = dict(zip(names, record))
                        result = evaluate(row["measured_mv"], row["cold_c"], row.get("anchor_c"), tolerance_c)
                        writer.writerow([*record, *(result[name] for name in AUDIT)])
                        counts[result["status"]] += 1
            except csv.Error as error:
                raise ValueError(f"line {reader.line_num}: {error}") from error
        if not counts:
            raise ValueError("CSV contains no data records")
        os.replace(pending, target)
        pending = None
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    return counts


class NumericArgumentParser(argparse.ArgumentParser):
    # Older argparse versions misclassify negative exponential literals as options.
    def _parse_optional(self, arg_string):
        if re.fullmatch(r"-(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)[Ee][+-]?[0-9]+", arg_string):
            return None
        return super()._parse_optional(arg_string)


def make_parser():
    parser = NumericArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    reading = subs.add_parser("reading", help="inspect one differential voltage and cold-junction reading")
    reading.add_argument("measured_mv", metavar="MV")
    reading.add_argument("cold_c", metavar="COLD_C")
    reading.add_argument("--anchor-c", metavar="C", help="independent hot-junction reference")
    reading.add_argument("--tolerance-c", type=tolerance, metavar="C", help="flag absolute anchor residual above C")
    bounds = subs.add_parser("bounds", help="propagate bounded voltage and terminal-temperature errors")
    bounds.add_argument("measured_mv", type=finite_number)
    bounds.add_argument("cold_c", type=finite_number)
    bounds.add_argument("--voltage-error-mv", type=nonnegative_bound, required=True)
    bounds.add_argument("--cold-error-c", type=nonnegative_bound, required=True)
    batch = subs.add_parser("convert", help="append a row-by-row measurement audit to a logger CSV")
    batch.add_argument("input", type=Path)
    batch.add_argument("output", type=Path)
    batch.add_argument("--tolerance-c", type=tolerance, metavar="C", help="flag absolute anchor residual above C")
    table = subs.add_parser("table", help="print the integer-degree Type K reference table as CSV")
    table.add_argument("--start", type=int, default=int(MIN_C))
    table.add_argument("--stop", type=int, default=int(MAX_C), help="inclusive upper limit in °C")
    table.add_argument("--step", type=int, default=1, help="positive step in °C")
    return parser


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "table":
            if not MIN_C <= args.start <= args.stop <= MAX_C or args.step < 1:
                raise ValueError("table needs -270 <= start <= stop <= 1372 and a positive step")
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["temperature_c", "ice_reference_mv"])
            for temperature in range(args.start, args.stop + 1, args.step):
                writer.writerow([temperature, emf_mv(temperature)])
            return 0
        if args.command == "bounds":
            # The Type K reference function is monotone in both independent inputs.
            endpoints = []
            for sign in (-1, 1):
                reading = evaluate(args.measured_mv + sign * args.voltage_error_mv,
                                   args.cold_c + sign * args.cold_error_c)
                endpoints.append(reading)
            body = {"lower": endpoints[0], "upper": endpoints[1],
                    "voltage_error_mv": args.voltage_error_mv, "cold_error_c": args.cold_error_c}
            print(json.dumps(body, ensure_ascii=False, allow_nan=False, indent=2))
            return int(any(row["status"] != "ok" for row in endpoints))
        if args.command == "reading":
            if args.anchor_c is not None and not args.anchor_c.strip():
                raise ValueError("--anchor-c requires a numeric reading")
            if args.tolerance_c is not None and args.anchor_c is None:
                raise ValueError("--tolerance-c requires --anchor-c")
            audit = evaluate(args.measured_mv, args.cold_c, args.anchor_c, args.tolerance_c)
            print(json.dumps(audit, ensure_ascii=False, allow_nan=False, indent=2))
            return int(audit["status"] != "ok")
        counts = convert(args.input, args.output, args.tolerance_c)
        total = sum(counts.values())
        detail = ", ".join(f"{status}={n}" for status, n in sorted(counts.items()))
        print(f"{total} records written to {args.output} ({detail})", file=sys.stderr)
        return int(total != counts["ok"])
    except (OSError, ValueError) as error:
        print(f"junction-log: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
