#!/usr/bin/env python3
"""Compile an outside chart into bead-loading order or recover the chart."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from pattern import compile_pattern, decode, json_text, PatternError, read_json, unwind


def bundle(order, dest):
    from exports import preview, sheet
    meta, rows, needle = decode(order)
    if dest.exists():
        raise PatternError(f"output directory already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as scratch:
        stage = Path(scratch) / "bundle"
        stage.mkdir()
        (stage / "order.json").write_text(json_text(order), encoding="utf-8")
        preview(stage / "preview.svg", meta, rows)
        sheet(stage / "sheet.pdf", order, meta, rows, needle)
        stage.rename(dest)
    print(f"{meta['title']}: {len(needle)} beads, {len(rows)} rounds, {len(order['load_runs'])} loading runs")
    print(f"{dest}/sheet.pdf  {dest}/preview.svg  {dest}/order.json")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for mode, help_text in [("compile", "convert a draft into a new stringing bundle"),
                            ("render", "regenerate the bundle from needle order alone"),
                            ("unwind", "recover the source chart as JSON on standard output")]:
        sub = commands.add_parser(mode, help=help_text)
        sub.add_argument("input", type=Path, help="draft JSON" if mode == "compile" else "order JSON")
        if mode != "unwind":
            sub.add_argument("output", type=Path, help="new output directory")
    args = cli.parse_args()
    try:
        data = read_json(args.input)
        if args.command == "unwind":
            sys.stdout.write(json_text(unwind(data)))
        else:
            bundle(compile_pattern(data) if args.command == "compile" else data, args.output)
    except (PatternError, json.JSONDecodeError, UnicodeError, OSError, ImportError) as exc:
        cli.exit(2, f"bead-rung: {exc}\n")


if __name__ == "__main__":
    main()
