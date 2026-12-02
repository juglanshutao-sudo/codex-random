#!/usr/bin/env python3
"""Convert, replay and inspect finite positive integer friezes."""
import argparse
import json
import sys
import tempfile
from pathlib import Path

from frieze import Invalid, solve, verify
from tracing import trace


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("duplicate_field", "JSON object repeats a field.", field=key)
        result[key] = value
    return result


def read_doc(path):
    if path == "-":
        data = sys.stdin.buffer.read(8_000_001)
    else:
        with open(path, "rb") as stream:
            data = stream.read(8_000_001)
    if len(data) > 8_000_000:
        raise Invalid("file_size", "Input exceeds 8 MB.")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)


def emit(path, data):
    if path == "-":
        sys.stdout.write(data)
        return
    dest = Path(path)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=dest.parent, encoding="utf-8",
                                         prefix=".atlas-", delete=False) as stream:
            staged = Path(stream.name)
            stream.write(data)
        staged.replace(dest)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def sheet(doc):
    vertices = doc["vertices"]
    rows = doc["rows"]
    labelled = json.dumps(vertices, ensure_ascii=False)
    lines = [f"Frieze Atlas   |   {len(vertices)}-gon", f"Cyclic labels  {labelled}",
             "Quiddity      " + " ".join(map(str, doc["quiddity"])), "",
             "ONE PERIOD    d is the clockwise chord length; rightmost values wrap.",
             "              Each displayed row starts at the column printed in brackets."]
    n = len(vertices)
    width = max(3, max(len(str(max(row))) for row in rows)+2)
    # Put cell [d,i] at x proportional to i+d/2. The square of four
    # neighbours is then a real diamond, including at the cyclic seam.
    for d, row in enumerate(rows):
        start = -(d//2) % n
        rotated = row[start:] + row[:start]
        offset = " "*(width//2) if d % 2 else ""
        lines.append(f"d={d:>3} [i={start:>3}]  " + offset + "".join(f"{v:>{width}}" for v in rotated))
    lines.extend(["", "EAR PROOF     left / removed tip / right  →  exposed diagonal"])
    for k, (a, tip, b) in enumerate(doc["certificate"]["ears"], 1):
        lines.append(f"{k:>3}. {a} / {tip} / {b}  →  {a} — {b}")
    lines.append("Base triangle  " + " · ".join(doc["certificate"]["base"]))
    lines.append(f"Checked {n*(n-1)} cyclic diamond determinants.")
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("solve", "convert a labelled triangulation, quiddity or full frieze to a JSON bundle"),
        ("verify", "replay a saved certificate and check all representations"),
        ("show", "print one staggered period and the labelled ear proof"),
        ("trace", "explain one chord by adding labels across adjacent triangles")]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("input", help="UTF-8 JSON file, or - for stdin")
        if name == "trace":
            cmd.add_argument("start", help="label of the starting vertex")
            cmd.add_argument("end", help="label of the ending vertex")
        cmd.add_argument("-o", "--output", default="-", help="output file (default stdout)")
    args = parser.parse_args()
    try:
        doc = read_doc(args.input)
        if args.command == "verify":
            verify(doc)
            n = len(doc["vertices"])
            output = f"verified: {n} labels, {n-3} ear steps, {n*(n-1)} unit diamonds\n"
        else:
            doc = solve(doc)
            if args.command == "solve":
                output = json.dumps(doc, ensure_ascii=False, indent=2)+"\n"
            elif args.command == "trace":
                output = trace(doc, args.start, args.end)
            else:
                output = sheet(doc)
        emit(args.output, output)
    except (OSError, ValueError, RecursionError) as err:
        detail = err.details if isinstance(err, Invalid) else dict(error="input_output", message=str(err))
        print(json.dumps(detail, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
