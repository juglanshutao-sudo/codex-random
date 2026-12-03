#!/usr/bin/env python3
"""Inspect, replay, or compare Unicode bidirectional line maps."""
import argparse
import difflib
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from layout import build


def parse_cuts(value):
    if not value:
        return []
    try:
        return [int(i) for i in value.split(",")]
    except ValueError:
        raise ValueError("breaks must be scalar offsets separated by commas") from None


def read_utf8(path):
    data = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return data.decode("utf-8")  # Preserve CRLF and BOM as input scalars.


def save_report(path, report):
    target = Path(path)
    pending = None
    try:
        with NamedTemporaryFile("w", dir=target.parent, encoding="ascii", delete=False) as f:
            pending = Path(f.name)
            json.dump(report, f, ensure_ascii=True, indent=2)
            f.write("\n")
        os.replace(pending, target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def replay(path):
    saved = json.loads(read_utf8(path))
    if not isinstance(saved, dict) or saved.get("schema") != "bidi-run-sheet/1":
        raise ValueError("expected bidi-run-sheet/1 JSON")
    source = saved.get("input")
    if not isinstance(source, dict) or set(source) != {"text", "base", "breaks"}:
        raise ValueError("missing replay input")
    if not isinstance(source["breaks"], list) or not all(type(c) is int for c in source["breaks"]):
        raise ValueError("replay breaks must be an array of scalar offsets")
    fresh = build(source["text"], source["base"], source["breaks"])
    if saved != fresh:
        raise ValueError("stored map / engine fingerprint differs from recomputed report")
    return fresh


def cell(value):
    return "-" if value is None else str(value)


def row(r):
    return (f'{r["logical"]:>5}  {r["token"]:<9} {r["code"]:<8} {r["bidi"]:<4} '
            f'{r["utf8"][0]:>4}..{r["utf8"][1]:<4} {r["utf16"][0]:>4}..{r["utf16"][1]:<4} '
            f'{cell(r["paragraph_level"]):>3} -> {cell(r["line_level"]):<3} '
            f'{r["line"]}:{cell(r["visual"])}')


HEADER = "    L  token     scalar   bidi  UTF-8       UTF-16     para->line  row:slot"


def pick(rep, query):
    pieces = query.split(":")
    kind = pieces[0]
    try:
        coords = [int(v) for v in pieces[1:]]
    except ValueError:
        coords = []
    if any(v < 0 for v in coords):
        raise ValueError("coordinates start at zero")
    chars = rep["chars"]
    if kind in ("scalar", "utf16", "byte") and len(coords) == 1:
        n = coords[0]
        if kind == "scalar" and n < len(chars):
            return chars[n]
        if kind != "scalar":
            key = "utf16" if kind == "utf16" else "utf8"
            for r in chars:
                if r[key][0] <= n < r[key][1]:
                    return r
    elif kind == "visual" and len(coords) == 2:
        line, v = coords
        if line < len(rep["lines"]):
            backward = rep["lines"][line]["visual_to_logical"]
            if v < len(backward):
                return chars[backward[v]]
    else:
        raise ValueError("pick scalar:N, byte:N, utf16:N, or visual:ROW:SLOT")
    raise ValueError(f"coordinate outside the report: {query}")


def display(rep, selection=None):
    print(f'BIDI RUN SHEET  |  Unicode {rep["unicode"]}  |  {rep["engine"]}')
    print(f'{len(rep["chars"])} scalars  /  {len(rep["paragraphs"])} paragraphs  /  {len(rep["lines"])} lines')
    if selection is not None:
        print(HEADER)
        print(row(selection))
        return
    for i, p in enumerate(rep["paragraphs"]):
        print(f'\nP{i}  [{p["start"]},{p["end"]})  base={p["base_level"]}')
        for tag in p["isolates"]:
            close = cell(tag["pdi"]) if tag["pdi"] is not None else "unmatched"
            print(f'  {tag["kind"]} at {tag["open"]}  PDI {close}  depth={tag["depth"]}  end={tag["end"]}')
        if p["orphan_pdi"]:
            print("  unmatched PDI at", *p["orphan_pdi"])
    for i, line in enumerate(rep["lines"]):
        start, end = line["start"], line["end"]
        order = line["visual_to_logical"]
        print(f'\nLINE {i}  /  P{line["paragraph"]}  /  scalars [{start},{end})')
        print("  left -> right  " + " | ".join(rep["chars"][j]["token"] for j in order))
        print("  visual -> L    " + " ".join(map(str, order)))
        print("  L -> slot      " + " ".join(map(cell, line["logical_to_visual"])))
        if end > start:
            print(HEADER)
            for r in rep["chars"][start:end]:
                print(row(r))


def describe(r):
    return f'L{r["logical"]}:{r["token"]} at {r["line"]}:{cell(r["visual"])} level {cell(r["line_level"])}'


def compare(a, b):
    sa, sb = a["input"]["text"], b["input"]["text"]
    matcher = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
    print("BEFORE -> AFTER   (unchanged scalar subsequences aligned in logical order)")
    changes = 0
    for tag, i, j, k, l in matcher.get_opcodes():
        if tag == "equal":
            for x, y in zip(a["chars"][i:j], b["chars"][k:l]):
                if any(x[f] != y[f] for f in ("line", "visual", "paragraph_level", "line_level")):
                    print("move   ", describe(x), " -> ", describe(y))
                    changes += 1
        else:
            for r in a["chars"][i:j]:
                print("remove ", describe(r))
                changes += 1
            for r in b["chars"][k:l]:
                print("insert ", describe(r))
                changes += 1
    print(f'{changes} scalar changes')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="read UTF-8 bytes and inspect the resulting lines")
    inspect.add_argument("file", help="UTF-8 file, or - for stdin")
    inspect.add_argument("--base", choices=["auto", "ltr", "rtl"], default="auto")
    inspect.add_argument("--breaks", default="", help="interior scalar boundaries, e.g. 8,19")
    inspect.add_argument("--pick", help="scalar:N, byte:N, utf16:N, or visual:ROW:SLOT")
    inspect.add_argument("--save", help="write replayable ASCII-safe JSON atomically")
    replay_parser = sub.add_parser("replay", help="recompute a saved sheet and verify every field")
    replay_parser.add_argument("file")
    replay_parser.add_argument("--pick")
    diff = sub.add_parser("diff", help="replay two maps and compare scalar positions")
    diff.add_argument("before")
    diff.add_argument("after")
    args = parser.parse_args(argv)
    try:
        if args.command == "diff":
            compare(replay(args.before), replay(args.after))
            return 0
        if args.command == "inspect":
            report = build(read_utf8(args.file), args.base, parse_cuts(args.breaks))
            selected = pick(report, args.pick) if args.pick else None
            if args.save:
                if args.file != "-" and Path(args.file).resolve() == Path(args.save).resolve():
                    raise ValueError("choose a report path different from the source text")
                save_report(args.save, report)
        else:
            report = replay(args.file)
            selected = pick(report, args.pick) if args.pick else None
            print("REPLAY OK")
        display(report, selected)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
