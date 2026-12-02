#!/usr/bin/env python3
"""Plan shelf relocations, replay instructions, and verify a physical barcode rescan."""
import argparse
import csv
import json
import sys

from shelfcore import BARCODE, Book, check_plan, compare_rescan, filing_key, make_plan


def source(path):
    if path == "-":
        return open(sys.stdin.fileno(), encoding="utf-8-sig", newline="", closefd=False)
    return open(path, encoding="utf-8-sig", newline="")


def read_rows(path, columns, role):
    with source(path) as stream:
        reader = csv.reader(stream, strict=True)
        start = 1
        errors = []
        rows = {}
        try:
            header = next(reader, [])
            if header != columns:
                raise ValueError(f"{role} line 1: expected CSV header {','.join(columns)}")
            while True:
                start = reader.line_num + 1
                row = next(reader, None)
                if row is None:
                    break
                if len(row) != len(columns):
                    errors.append(f"{role} line {start}: expected {len(columns)} fields, found {len(row)}")
                    continue
                barcode = row[0]
                if not BARCODE.fullmatch(barcode):
                    errors.append(f"{role} line {start}: barcode must contain visible ASCII without spaces: {barcode!r}")
                elif barcode in rows:
                    errors.append(f"{role} line {start}: duplicate barcode {barcode!r}, first seen on line {rows[barcode][0]}")
                else:
                    rows[barcode] = (start, row[-1])
        except csv.Error as exc:
            errors.append(f"{role} line {start}: malformed CSV: {exc}")
        if errors:
            raise ValueError("\n".join(errors))
        return rows


def load_scan(path, catalog):
    columns = ["barcode", "call_number"]
    scanned = read_rows(path, ["barcode"] if catalog else columns, "scan")
    labels = read_rows(catalog, columns, "catalog") if catalog else scanned
    books, errors = [], []
    for barcode, (scan_line, _) in scanned.items():
        where = f"scan line {scan_line}"
        if barcode not in labels:
            errors.append(f"{where}: barcode {barcode!r} is missing from catalog")
            continue
        label_line, label = labels[barcode]
        if catalog:
            where += f", catalog line {label_line}"
        try:
            key = filing_key(label)
        except ValueError as exc:
            errors.append(f"{where}: {barcode!r} {label!r}: {exc}")
            continue
        books.append(Book(barcode, label, scan_line, label_line if catalog else None, key))
    if errors:
        raise ValueError("\n".join(errors))
    return books


def render_moves(scan, moves):
    records = {r["barcode"]: r for r in scan}

    def describe(barcode):
        label = " ".join(records[barcode]["call_number"].split())
        return f"{barcode} [{label}]"

    for i, move in enumerate(moves, 1):
        before = move["before"]
        destination = "at the right end" if before is None else "immediately before " + describe(before)
        print(f"{i}. Lift {describe(move['barcode'])} and place it {destination}.")


def render(plan):
    print(f"{len(plan['scan'])} scanned | {len(plan['anchors'])} stay in place | {len(plan['moves'])} minimum relocations")
    if plan["moves"]:
        render_moves(plan["scan"], plan["moves"])
    else:
        print("Shelf is in filing order.")


def render_rescan(plan, report):
    print(f"{report['observed_count']} scanned | {report['expected_count']} expected | {report['matched_count']} matched")
    if report["status"] == "verified":
        print("Verified. Every barcode is in its saved target position.")
    elif report["status"] == "order_mismatch":
        print(f"Minimum relocations remaining to reach the saved target: {report['minimum_common_relocations']}.")
        render_moves(plan["scan"], report["moves"])
    else:
        for item in report["missing"]:
            label = " ".join(item["call_number"].split())
            print(f"Missing {item['barcode']} [{label}] at target position {item['target_position']}.")
        for item in report["unexpected"]:
            print(f"Unexpected {item['barcode']} at rescan position {item['rescan_position']} (line {item['rescan_line']}).")
        print(f"Minimum relocations among matched books alone: {report['minimum_common_relocations']}.")
        print("Reconcile the inventory and rescan to obtain a full move list.")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("plan", "print a move list or save it as JSON"),
                            ("replay", "check a saved plan and emit the repaired shelf as CSV")]:
        command = commands.add_parser(name, help=help_text, description=help_text)
        command.add_argument("scan", help="physical-order UTF-8 CSV, or - for stdin")
        command.add_argument("--catalog", help="barcode,call_number CSV for a barcode-only scan")
        if name == "plan":
            command.add_argument("--json", action="store_true", help="emit the replayable plan with scan evidence")
        else:
            command.add_argument("plan_file", help="plan JSON from plan --json, or - for stdin")
    rescan = commands.add_parser("rescan", help="compare a fresh barcode scan to the saved target shelf")
    rescan.add_argument("plan_file", help="saved plan JSON with original inventory")
    rescan.add_argument("observed", help="left-to-right CSV with header barcode, or - for stdin")
    rescan.add_argument("--json", action="store_true", help="emit inventory differences and remaining relocations")
    args = parser.parse_args()
    paths = [getattr(args, name, None) for name in ("scan", "catalog", "plan_file", "observed")]
    if paths.count("-") > 1:
        parser.error("only one input can use stdin")
    try:
        if args.command in {"replay", "rescan"}:
            with source(args.plan_file) as stream:
                plan = json.load(stream, object_pairs_hook=unique_fields)
        if args.command == "rescan":
            observed = read_rows(args.observed, ["barcode"], "rescan")
            report = compare_rescan(plan, observed)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                render_rescan(plan, report)
            return 0 if report["status"] == "verified" else 1
        books = load_scan(args.scan, args.catalog)
        if args.command == "plan":
            plan = make_plan(books)
            if args.json:
                print(json.dumps(plan, indent=2))
            else:
                render(plan)
        else:
            result = check_plan(books, plan)
            by_barcode = {b.barcode: b for b in books}
            writer = csv.writer(sys.stdout)
            writer.writerow(["barcode", "call_number"])
            writer.writerows((code, by_barcode[code].call_number) for code in result)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"shelf: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
