#!/usr/bin/env python3
"""Read-only Marlin extrusion ledger. Uses millimetres, grams, and g/cm³."""
import argparse
import csv
import gzip
import json
import os
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
import re
import sys
import tempfile

D = Decimal
PI = D("3.141592653589793238462643383")
ZERO = D(0)
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
PARAM = re.compile(r"\s*([A-Z])\s*(" + NUMBER + r")?", re.I)
COMMAND = re.compile(r"([GMT])([0-9]+)(?![.0-9])", re.I)
UNCHARGED = set("G4 G28 M18 M73 M84 M104 M105 M106 M107 M109 M140 M190 M201 M203 M204 M205 M220 M400".split())
REASONS = {
    "G10": "firmware retraction has no explicit E length", "G11": "firmware recovery has no explicit E length",
    "G20": "inch units are outside the millimetre model", "M200": "volumetric extrusion requires a different E unit",
    "M209": "automatic firmware retraction changes E motion", "M221": "non-default flow changes the driven length",
    "M600": "filament change can draw material outside the file", "M701": "firmware loading has unknown length",
    "M702": "firmware unloading has unknown length",
}
FIELDS = ["line", "layer", "command", "mode", "position_mm", "delta_mm", "repaid_mm",
          "debt_mm", "fresh_mm", "total_mm", "total_g", "source"]


class InputError(ValueError):
    pass


def plain(value):
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def parse_words(tail, line):
    pos = 0
    words = {}
    while pos < len(tail):
        m = PARAM.match(tail, pos)
        if not m:
            raise InputError(f"line {line}: invalid G-code near {tail[pos:pos+24]!r}")
        key, raw = m.group(1).upper(), m.group(2)
        if key in words or key in ("G", "M"):
            raise InputError(f"line {line}: duplicate word or additional command {key}")
        if raw is not None and len(raw) > 20:
            raise InputError(f"line {line}: overlong numeric word {key}")
        words[key] = D(raw) if raw is not None else None
        pos = m.end()
    return words


def read_command(src, line):
    code = src.partition(";")[0].strip()
    if not code:
        return None, {}
    m = COMMAND.match(code)
    if not m:
        raise InputError(f"line {line}: expected plain-text G/M/T command: {code[:32]!r}")
    cmd = m.group(1).upper() + str(int(m.group(2)))
    if cmd == "M117":
        return cmd, {}
    return cmd, parse_words(code[m.end():], line)


def analyze(lines, diameter, density, available, write_row=None):
    factor = PI * diameter ** 2 * density / 4000
    absolute = True
    position = debt = total = positive = ZERO
    first = None
    segments = []
    layer, layer_start, segment_base, layer_index = "preamble", 1, ZERO, -1
    line = moves = pulls = 0

    def segment(end):
        if end >= layer_start:
            segments.append({"layer": layer, "first_line": layer_start, "last_line": end,
                             "fresh_mm": plain(total - segment_base),
                             "fresh_g": plain((total - segment_base) * factor)})

    for line, raw in enumerate(lines, 1):
        src = raw.strip()
        marker = re.fullmatch(r";\s*LAYER:\s*(-?\d+)\s*", src, re.I)
        if marker or src.upper() == ";LAYER_CHANGE":
            segment(line - 1)
            layer_index = int(marker.group(1)) if marker else layer_index + 1
            layer, layer_start, segment_base = str(layer_index), line, total
            continue
        cmd, p = read_command(src, line)
        if cmd is None:
            continue
        if "T" in p and p["T"] != 0:
            raise InputError(f"line {line}: multiple tools are outside the single-spool model")
        if cmd in UNCHARGED or cmd == "M117":
            continue
        if cmd == "T0" and not p:
            continue
        if cmd.startswith("T"):
            raise InputError(f"line {line}: unsupported tool selection {cmd}")
        if cmd in ("G90", "G91", "M82", "M83", "G21") and not p:
            if cmd != "G21":
                absolute = cmd in ("G90", "M82")
            continue
        if cmd in ("M200", "M209", "M221"):
            non_tool = {k:v for k,v in p.items() if k != "T"}
            if (cmd == "M200" and non_tool in ({"D": ZERO}, {"S": ZERO}) or
                cmd == "M209" and non_tool == {"S": ZERO} or
                cmd == "M221" and non_tool == {"S": D(100)}):
                continue
        if cmd not in ("G0", "G1", "G92"):
            raise InputError(f"line {line}: {cmd}: {REASONS.get(cmd, 'unsupported command')}")
        allowed = "XYZE" if cmd == "G92" else "XYZEF"
        if any(key not in allowed or val is None for key,val in p.items()) or (cmd == "G92" and not p):
            raise InputError(f"line {line}: invalid or unsupported {cmd} parameters")
        if "E" not in p:
            continue
        if cmd == "G92":
            position = p["E"]
            delta = repaid = fresh = ZERO
        else:
            moves += 1
            delta = p["E"] - position if absolute else p["E"]
            position += delta
            repaid = min(debt, max(delta, ZERO))
            fresh = max(ZERO, delta - repaid)
            debt = debt - repaid + max(-delta, ZERO)
            positive += max(delta, ZERO)
            total += fresh
            pulls += delta < 0
        grams = total * factor
        crossing = first is None and grams > available
        if write_row or crossing:
            row = dict(zip(FIELDS, [line, layer, cmd, "absolute" if absolute else "relative",
                                    *map(plain, (position, delta, repaid, debt, fresh, total, grams)), src]))
            if crossing:
                first = {**row, "before_g": plain((total - fresh) * factor)}
            if write_row:
                write_row(row)
    if not moves:
        raise InputError("file contains no supported extrusion moves")
    segment(line)
    return {"file_lines": line, "extrusion_moves": moves, "retraction_moves": pulls,
            "diameter_mm": plain(diameter), "density_g_cm3": plain(density),
            "available_g": plain(available), "fresh_mm": plain(total),
            "fresh_g": plain(total * factor), "remaining_g": plain(available - total * factor),
            "positive_mm": plain(positive), "final_retraction_debt_mm": plain(debt),
            "status": "short" if first else "enough", "first_short": first, "segments": segments}


def decimal_arg(value):
    if not re.fullmatch(NUMBER, value) or len(value) > 40:
        raise argparse.ArgumentTypeError("expected a finite decimal number")
    return D(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="UTF-8 .gcode or .gcode.gz")
    parser.add_argument("--diameter", type=decimal_arg, required=True, metavar="MM")
    parser.add_argument("--density", type=decimal_arg, required=True, metavar="G/CM3")
    parser.add_argument("--available", type=decimal_arg, required=True, metavar="G")
    parser.add_argument("--json", action="store_true", help="report exact decimal strings and layer totals")
    parser.add_argument("--trace", type=Path, help="write a CSV of every explicit E move and reset")
    args = parser.parse_args()
    if args.diameter <= 0 or args.density <= 0 or args.available < 0:
        parser.error("diameter and density must be positive; available grams must be nonnegative")
    tmp = None
    try:
        if args.trace and (args.trace.resolve() == args.file.resolve() or
                           (args.trace.exists() and args.trace.samefile(args.file))):
            raise InputError("trace must differ from input")
        with ExitStack() as stack:
            opener = gzip.open if args.file.suffix.lower() == ".gz" else open
            lines = stack.enter_context(opener(args.file, "rt", encoding="utf-8-sig"))
            row_writer = None
            if args.trace:
                f = stack.enter_context(tempfile.NamedTemporaryFile(mode="w", dir=args.trace.parent,
                                        encoding="utf-8", newline="", delete=False))
                tmp = Path(f.name)
                writer = csv.DictWriter(f, FIELDS)
                writer.writeheader()
                row_writer = writer.writerow
            result = analyze(lines, args.diameter, args.density, args.available, row_writer)
        if tmp:
            os.replace(tmp, args.trace)
            tmp = None
    except (InputError, UnicodeError, OSError, EOFError) as exc:
        print(f"spool: {exc}", file=sys.stderr)
        return 2
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        enough = result["status"] == "enough"
        print("按指令估算：" + ("余量足够" if enough else "余量不足"))
        print(f"新料 {result['fresh_mm']} mm / {D(result['fresh_g']):.6f} g，"
              f"可用 {result['available_g']} g，预计结余 {D(result['remaining_g']):+.6f} g")
        if result["first_short"]:
            r = result["first_short"]
            print(f"首次超过余量在第 {r['line']} 行（{r['layer']}），{r['source']}")
            print(f"该行新料 {r['fresh_mm']} mm，累计从 {D(r['before_g']):.6f} 到 {D(r['total_g']):.6f} g")
    return 1 if result["status"] == "short" else 0


if __name__ == "__main__":
    sys.exit(main())
