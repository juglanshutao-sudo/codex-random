"""Command-line entry point for Cell Reckoner."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from contextlib import nullcontext

from formula import NUMBER, address, coordinates
from workbook import Workbook, display

FORMAT = "cell-reckoner/1"


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def load(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        data = json.load(stream, object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("cells"), dict):
        raise ValueError(f"expected a {FORMAT} workbook with a cells object")
    return Workbook(data["cells"])


def save(book, dest):
    """Link a fully written sibling temp file; concurrent writers cannot clobber a revision."""
    dest = Path(dest)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                     prefix=".reckon-", delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump({"format":FORMAT, "cells":book.sources}, stream, ensure_ascii=False,
                      indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            try:
                os.link(temp, dest)
            except FileExistsError:
                raise ValueError(f"destination already exists: {dest}. Choose a new revision filename.") from None
        finally:
            temp.unlink(missing_ok=True)


def csv_workbook(path):
    cells = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for row, fields in enumerate(csv.reader(stream, strict=True), 1):
            for column, field in enumerate(fields, 1):
                cell = address(row, column)
                if not field:
                    continue
                if re.fullmatch(rf"[+-]?{NUMBER}", field, re.ASCII):
                    cells[cell] = float(field)
                else:
                    cells[cell] = field
    return Workbook(cells)


def dump(data):
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))


def label(value):
    if value is None:
        return "·"
    if type(value) is float:
        return format(value, ".12g")
    return json.dumps(value, ensure_ascii=False)


def print_trace(trace):
    print(f"EDIT {trace['line']}  {trace['note']}")
    for cell, edges in trace["edges"].items():
        details = [f"+{p}" for p in edges["added"]] + [f"-{p}" for p in edges["removed"]]
        print(f"  {cell} inputs  {' '.join(details)}")
    for cell in trace["order"]:
        step = trace["updates"][cell]
        print(f"  {cell:>6}  {label(step['before'])} → {label(step['after'])}")
    for item in trace["cycles"]:
        print(f"  cycle  {' → '.join(item['cycle'])}   members  {', '.join(item['members'])}")
    print(f"  {len(trace['order'])} visited, {trace['reused']} cached stored cells reused")


def replay(book, path, machine):
    context = nullcontext(sys.stdin) if path == "-" else Path(path).open(encoding="utf-8-sig")
    with context as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line, object_pairs_hook=unique_keys)
                if not isinstance(event, dict) or "set" not in event or set(event)-{"set","note"}:
                    raise ValueError("expected an object with set and optional note")
                note = event.get("note", "")
                if not isinstance(note, str):
                    raise ValueError("note must be text")
                trace = book.edit(event["set"])
            except ValueError as error:
                raise ValueError(f"edit line {line_number}: {error}") from error
            trace.update(line=line_number, note=note)
            if machine:
                dump(trace)
            else:
                print_trace(trace)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Recalculate a single-sheet workbook and explain edit impact.")
    sub = parser.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import-csv", help="import a UTF-8 CSV with A1 at top left")
    imp.add_argument("csv")
    imp.add_argument("output", help="new workbook filename")
    run = sub.add_parser("run", help="replay JSONL edits and print a trace")
    run.add_argument("workbook")
    run.add_argument("edits", help="JSONL path or - for stdin")
    run.add_argument("--save", metavar="NEW_FILE", help="write a new revision after successful replay")
    show = sub.add_parser("show", help="list the current values in sheet order")
    show.add_argument("workbook")
    inspect = sub.add_parser("inspect", help="explain one cell, its edges and any root cause")
    inspect.add_argument("workbook")
    inspect.add_argument("cell")
    inspect.add_argument("--all-causes", action="store_true",
                         help="trace one path per distinct stored root error in all upstream branches")
    for command in [run, show, inspect]:
        command.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    try:
        if args.command == "import-csv":
            book = csv_workbook(args.csv)
            save(book, args.output)
            print(f"Imported {len(book.sources)} stored cells into {args.output}")
            return 0
        book = load(args.workbook)
        if args.command == "run":
            replay(book, args.edits, args.json)
            if args.save:
                save(book, args.save)
        elif args.command == "inspect":
            info = book.explain(args.cell)
            if args.all_causes:
                info["causes"] = book.causes(args.cell)
            if args.json:
                dump(info)
            else:
                print(f"{info['cell']}  {label(info['source'])}  →  {label(info['value'])}")
                print("  inputs     " + (", ".join(info["precedents"]) or "∅"))
                print("  dependents " + (", ".join(info["dependents"]) or "∅"))
                if "path" in info:
                    print(f"  cause      {' → '.join(info['path'])}   {info['root_error']}  {info['message']}")
                if "cycle" in info:
                    print("  cycle      " + " → ".join(info["cycle"]))
                    print("  members    " + ", ".join(info["members"]))
                if args.all_causes:
                    print(f"  upstream root errors: {len(info['causes'])}")
                    for cause in info["causes"]:
                        print(f"    {' → '.join(cause['path'])}   {cause['code']}  {cause['message']}")
                        if "cycle" in cause:
                            if len(cause["entry_to_cycle"]) > 1:
                                print("      entry  " + " → ".join(cause["entry_to_cycle"]))
                            print("      cycle  " + " → ".join(cause["cycle"]))
                            print("      group  " + ", ".join(cause["members"]))
        else:
            values = {c:display(book.values[c]) for c in sorted(book.sources, key=coordinates)}
            if args.json:
                dump(values)
            else:
                for c, value in values.items():
                    print(f"{c:>8}  {label(value)}")
    except (ValueError, OSError, csv.Error, RecursionError) as error:
        print(f"reckon: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
