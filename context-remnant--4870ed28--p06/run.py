#!/usr/bin/env python3
"""Inspect the lines left behind when test contexts are removed."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from model import ReportError, impact, inventory, read_inputs, selection


def quoted(label):
    return json.dumps(label, ensure_ascii=False)


def describe(result):
    totals = result["totals"]
    lines = [f"Lost {totals['lost']}  |  surviving {totals['surviving']}  |  never {totals['never']}"]
    for item in result["reports"]:
        lines.append(f"{item['id']}  {quoted(item['path'])}  sha256={item['sha256']}")
    for filename, file in result["files"].items():
        lines.append(f"\n{quoted(filename)}  (measured in {', '.join(file['measured_in'])})")
        if file["absent_from"]:
            lines.append("  file absent from " + ", ".join(file["absent_from"]))
        if file["excluded"]:
            lines.append("  excluded: " + ", ".join(map(str, file["excluded"])))
        for row in file["lines"]:
            parts = []
            for kind in ("removed", "remaining"):
                if row[kind]:
                    labels = (f"{quoted(name)} [{','.join(ids)}]" for name, ids in row[kind].items())
                    parts.append(f"{kind}: " + ", ".join(labels))
            lines.append(f"  {row['line']:>5}  {row['state']:<9} " + "  ".join(parts))
    return "\n".join(lines)


def write_result(text, output, inputs):
    if output is None:
        print(text)
        return
    dest = Path(output)
    for source in inputs:
        if dest.resolve() == Path(source).resolve() or (dest.exists() and dest.samefile(source)):
            raise ReportError("output would overwrite a source report; choose another path")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, mode="w", encoding="utf8") as stream:
            temp = Path(stream.name)
            stream.write(text + "\n")
        os.replace(temp, dest)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ls = commands.add_parser("list", help="enumerate exact measured context names")
    check = commands.add_parser("impact", help="subtract selected contexts and explain each line")
    for cmd in (ls, check):
        cmd.add_argument("reports", nargs="+", help="coverage.py JSON reports from one source revision")
        cmd.add_argument("--json", action="store_true", help="write machine-readable JSON")
        cmd.add_argument("-o", "--output", help="atomically replace this output file")
    check.add_argument("--drop", action="append", default=[], metavar="CONTEXT",
                       help="remove this exact context; repeat as needed")
    check.add_argument("--drop-test", action="append", default=[], metavar="NODEID",
                       help="remove this exact pytest node's setup, run and teardown contexts")
    check.add_argument("--fail-on-loss", action="store_true", help="return 1 after output if a line is lost")
    args = parser.parse_args(argv)
    try:
        data = read_inputs(args.reports)
        if args.command == "list":
            result = inventory(data)
            output = "\n".join(f"{row['statements']:>6}  {quoted(row['name'])}" for row in result)
            code = 0
        else:
            selected = selection(data.labels, args.drop, args.drop_test)
            result = impact(data, selected)
            output = "" if args.json else describe(result)
            code = int(args.fail_on_loss and result["totals"]["lost"] > 0)
        if args.json:
            output = json.dumps(result, indent=2, ensure_ascii=False)
        write_result(output, args.output, args.reports)
        return code
    except (ReportError, OSError, UnicodeError, RecursionError) as exc:
        print(f"context-remnant: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
