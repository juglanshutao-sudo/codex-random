#!/usr/bin/env python3
"""Generate or query a full-size multiple-scale fingerboard layout."""
import argparse
import csv
from dataclasses import asdict, fields
import json
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory

from bench import check_sheet, plan_code, write_sheet
from fan_geometry import Board, Spec, division
from fan_drawing import Drawing, write_pdf, write_svg

OPTIONS = {
    "treble": "speaking length of string 1, nut to theoretical saddle (mm)",
    "bass": "speaking length of last string, nut to theoretical saddle (mm)",
    "nut_spread": "transverse span between outer string centres at the nut (mm)",
    "bridge_spread": "transverse span between outer string centres at the theoretical saddle (mm)",
    "strings": "number of strings, evenly spaced at both ends",
    "frets": "number of frets to draw",
    "neutral": "perpendicular fret number; 0 sets the nut perpendicular",
    "nut_margin": "outer string centre to board edge, measured transversely at the nut (mm)",
    "end_extra": "distance along centreline from final fret to fingerboard end (mm)",
}


def measure(board, string, fret):
    if not 0 <= fret <= board.spec.frets:
        raise ValueError(f"fret must be between 0 and {board.spec.frets}")
    u = board.string_parameter(string)
    p = board.point(u, division(fret))
    n, b = board.point(u, 0), board.point(u, 1)
    previous = board.point(u, division(max(fret-1, 0)))
    return dict(string=string, fret=fret, scale_mm=dist(n, b), from_nut_mm=dist(n, p),
                from_previous_mm=dist(previous, p), remaining_mm=dist(p, b), x_mm=p[0], y_mm=p[1])


def unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"duplicate JSON option: {key}")
        values[key] = value
    return values


def read_spec(args):
    values = {}
    if args.spec:
        values = json.loads(args.spec.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        if type(values) is not dict or set(values) - set(OPTIONS):
            raise ValueError("spec must be a JSON object using the documented option names")
    for name in OPTIONS:
        if getattr(args, name, None) is not None:
            values[name] = getattr(args, name)
    return Spec(**values)


def generate(board, target):
    if target.exists():
        raise ValueError(f"output already exists: {target} (choose a new directory)")
    target.parent.mkdir(parents=True, exist_ok=True)
    spec = asdict(board.spec)
    fingerprint = plan_code(board.spec)
    drawing = Drawing(board)
    with TemporaryDirectory(dir=target.parent, prefix=".fan-datum-") as tmp:
        output = Path(tmp) / "plan"
        output.mkdir()
        (output/"spec.json").write_text(json.dumps(spec, indent=2)+"\n", encoding="utf-8")
        with (output/"measurements.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=measure(board, 1, 0))
            writer.writeheader()
            for string in range(1, board.spec.strings+1):
                for fret in range(board.spec.frets+1):
                    row = measure(board, string, fret)
                    writer.writerow({k: f"{v:.6f}" if type(v) is float else v for k, v in row.items()})
        write_svg(output/"template.svg", drawing, fingerprint)
        write_pdf(output/"a4-tiles.pdf", drawing, fingerprint)
        write_sheet(output/"bench-check.csv", board, drawing.tiles)
        output.rename(target)
    print(f"{target} | {fingerprint} | {drawing.tiles} A4 sheet(s) | "
          f"{board.spec.strings*(board.spec.frets+1)} measured intersections")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="create SVG, A4 PDF, CSV and reusable JSON spec")
    build.add_argument("--out", required=True, type=Path, help="new output directory")
    query = commands.add_parser("measure", help="measure a single string/fret intersection")
    query.add_argument("--string", required=True, type=int)
    query.add_argument("--fret", required=True, type=int)
    check = commands.add_parser("check-print", help="check actual paper readings from an exported job")
    check.add_argument("--spec", type=Path, required=True, help="exported spec.json for this print job")
    check.add_argument("--readings", type=Path, required=True, help="copy of bench-check.csv with measured_mm filled in")
    check.add_argument("--tolerance-mm", required=True, help="user-chosen absolute tolerance per checkpoint in mm")
    for command in (build, query):
        command.add_argument("--spec", type=Path, help="optional spec.json; flags override individual fields")
        for field in fields(Spec):
            command.add_argument("--"+field.name.replace("_","-"), type=field.type,
                                 help=f"{OPTIONS[field.name]} (default {field.default})")
    args = parser.parse_args()
    try:
        board = Board(read_spec(args))
        if args.command == "check-print":
            result = check_sheet(args.readings, board, Drawing(board).tiles, args.tolerance_mm)
            print(json.dumps(result, indent=2))
            parser.exit({"within_tolerance":0, "outside_tolerance":1, "incomplete":3}[result["status"]])
        elif args.command == "measure":
            print(json.dumps(measure(board, args.string, args.fret), indent=2))
        else:
            generate(board, args.out)
    except ImportError as error:
        parser.exit(2, f"Dependency error: {error}. Install requirements.txt.\n")
    except (ValueError, OSError) as error:
        parser.exit(2, f"Input/output error: {error}\n")


if __name__ == "__main__":
    main()
