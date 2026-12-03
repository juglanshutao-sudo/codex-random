#!/usr/bin/env python3
"""Command-line field book for station-equation alignments."""
import argparse
import csv
import io
import json
import sys

from alignment import InputError, load

REQUEST = ("id", "kind", "value", "end", "section", "end_section")
OUTPUT = ("id", "kind", "input_value", "input_end", "input_section", "input_end_section",
          "alignment", "unit", "status", "raw", "section", "side", "station",
          "end_raw", "end_section", "end_side", "end_station", "signed", "distance", "detail")


def work_order(route, path):
    rows = []
    seen = set()
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames is None or tuple(reader.fieldnames) != REQUEST:
            raise InputError(f"expected CSV header {','.join(REQUEST)}")
        for request in reader:
            if None in request or None in request.values():
                raise InputError(f"work order line {reader.line_num}: wrong number of fields")
            row_id, kind, value, end, section, end_section = (request[k] for k in REQUEST)
            if not row_id.strip() or row_id in seen:
                raise InputError(f"work order line {reader.line_num}: missing or duplicate id {row_id!r}")
            seen.add(row_id)
            try:
                matches = route.run(kind, value, end, section, end_section)
            except InputError as exc:
                raise InputError(f"work order line {reader.line_num}, {row_id}: {exc}") from exc
            for match in matches:
                rows.append({"id": row_id, "kind": kind, "input_value": value, "input_end": end,
                             "input_section": section, "input_end_section": end_section,
                             "alignment": route.name, "unit": route.unit, **match})
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=OUTPUT, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", help="alignment JSON file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inspect", help="check equations and print section table")
    commands.add_parser("coverage", help="survey all gaps and repeated labels across the alignment")
    forward = commands.add_parser("forward", help="find every station label at one raw distance")
    forward.add_argument("value", help="physical distance from route start")
    inverse = commands.add_parser("inverse", help="find every raw occurrence of a station")
    inverse.add_argument("value")
    inverse.add_argument("--section")
    distance = commands.add_parser("distance", help="list along-alignment distances for endpoint pairs")
    distance.add_argument("value")
    distance.add_argument("end")
    distance.add_argument("--section")
    distance.add_argument("--end-section")
    batch = commands.add_parser("batch", help="turn a field order CSV into a result CSV on stdout")
    batch.add_argument("order")
    args = parser.parse_args()
    try:
        route = load(args.route)
        if args.command == "batch":
            sys.stdout.write(work_order(route, args.order))
            return 0
        if args.command == "inspect":
            result = {"sections": route.describe()}
        elif args.command == "coverage":
            result = {"resolution": "0.000001", "ranges": route.coverage()}
        else:
            result = {"kind": args.command, "value": args.value,
                      "results": route.run(args.command, args.value, getattr(args, "end", ""),
                                           getattr(args, "section", ""), getattr(args, "end_section", ""))}
            if args.command == "distance":
                result["end"] = args.end
        print(json.dumps({"alignment": route.name, "unit": route.unit, **result}, ensure_ascii=False, indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"station: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
