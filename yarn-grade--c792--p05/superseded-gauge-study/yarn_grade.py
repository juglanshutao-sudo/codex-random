#!/usr/bin/env python3
"""Re-gauge one flat, symmetrically shaped knitting section."""
import argparse
import csv
import io
import json
import os
from dataclasses import dataclass
from fractions import Fraction as F
from math import ceil, floor, gcd
from pathlib import Path
import re
import sys
import tempfile


class PlanError(ValueError):
    pass


UNITS = {"cm": F(1), "in": F(127, 50)}
LIMIT = 20_000
FORMAT = "yarn-grade/1"


def fields(data, required, where):
    if not isinstance(data, dict):
        raise PlanError(f"{where} must be an object")
    missing = sorted(set(required) - data.keys())
    extra = sorted(data.keys() - set(required))
    if missing or extra:
        raise PlanError(f"{where}: missing {missing}, unexpected {extra}")


def number(value, label, minimum=0, whole=False):
    if type(value) not in (str, int, float) or not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,6})?", str(value)):
        raise PlanError(f"{label}: enter a nonnegative decimal with at most six decimal places")
    n = F(str(value))
    if n < minimum or n > LIMIT or (whole and n.denominator != 1):
        word = "integer" if whole else "number"
        raise PlanError(f"{label}: expected a {word} between {minimum} and {LIMIT}")
    return int(n) if whole else n


def positive(data, key):
    n = number(data[key], key)
    if not n:
        raise PlanError(f"{key} must be greater than zero")
    return n


def choice(value, choices, label):
    if not isinstance(value, str) or value not in choices:
        raise PlanError(f"{label} must be one of {', '.join(choices)}")
    return value


def gauge(data, out_unit, label):
    fields(data, ("unit", "stitches", "width", "rows", "height"), label)
    ratio = UNITS[out_unit] / UNITS[choice(data["unit"], UNITS, f"{label}.unit")]
    return (positive(data, "stitches") / positive(data, "width") * ratio,
            positive(data, "rows") / positive(data, "height") * ratio)


@dataclass(frozen=True)
class Job:
    name: str
    unit: str
    start: F
    end: F
    height: F
    stitch_density: F
    row_density: F
    repeat: int
    edges: int
    row_repeat: int
    first_side: str
    shape_on: str
    before: int
    after: int
    width_tol: F
    height_tol: F


def parse(raw):
    if not isinstance(raw, dict):
        raise PlanError("design must be an object")
    design = "pattern" if "pattern" in raw else "dimensions"
    fields(raw, ("name", "unit", "swatch", "rules", design), "design")
    name = raw["name"]
    if not isinstance(name, str) or not name.strip() or len(name) > 120 or not name.isprintable():
        raise PlanError("name must be 1–120 printable characters")
    unit = choice(raw["unit"], UNITS, "unit")
    sd, rd = gauge(raw["swatch"], unit, "swatch")
    target = raw[design]
    if design == "pattern":
        fields(target, ("start_stitches", "end_stitches", "rows", "gauge"), design)
        old_sd, old_rd = gauge(target["gauge"], unit, "pattern.gauge")
        a, b, n = (number(target[k], k, 1, True) for k in ("start_stitches", "end_stitches", "rows"))
        start, end, height = a / old_sd, b / old_sd, n / old_rd
    else:
        keys = ("start_width", "end_width", "height")
        fields(target, keys, design)
        start, end, height = (positive(target, k) for k in keys)
    r = raw["rules"]
    ints = ("stitch_repeat", "edge_stitches", "row_repeat", "plain_before", "plain_after")
    fields(r, (*ints, "first_side", "shape_on", "width_tolerance", "height_tolerance"), "rules")
    repeat, edges, row_multiple, before, after = (
        number(r[k], k, low, True) for k, low in zip(ints, (1, 0, 1, 0, 0)))
    return Job(name, unit, start, end, height, sd, rd, repeat, edges, row_multiple,
               choice(r["first_side"], ("RS", "WS"), "first_side"),
               choice(r["shape_on"], ("RS", "WS", "either"), "shape_on"),
               before, after, number(r["width_tolerance"], "width_tolerance"),
               number(r["height_tolerance"], "height_tolerance"))


def near(target, low, high, step, offset=0):
    """At most two counts flanking target on a clipped arithmetic progression."""
    left = ceil(F(low - offset, step))
    right = floor(F(high - offset, step))
    if left > right:
        return ()
    k = floor((target - offset) / step)
    return tuple(sorted({offset + step * min(right, max(left, j)) for j in (k, k + 1)}))


def bounds(target, tol, density, label):
    low, high = max(1, ceil((target - tol) * density)), floor((target + tol) * density)
    if low > LIMIT:
        raise PlanError(f"{label} requires more than the supported {LIMIT} stitches/rows")
    if low > high:
        raise PlanError(f"{label}: no integer count within tolerance; increase its tolerance")
    return low, min(high, LIMIT)


def layout(j):
    first = j.before + 1
    step = 1 if j.shape_on == "either" else 2
    first_eligible_side = j.first_side if first % 2 else ("WS" if j.first_side == "RS" else "RS")
    if step == 2 and first_eligible_side != j.shape_on:
        first += 1
    return first, step


def solve(j):
    sd, rd = j.stitch_density, j.row_density
    a, b, n = j.start * sd, j.end * sd, j.height * rd
    a_low, a_high = bounds(j.start, j.width_tol, sd, "start width")
    b_low, b_high = bounds(j.end, j.width_tol, sd, "end width")
    n_low, n_high = bounds(j.height, j.height_tol, rd, "height")
    n_low = max(n_low, j.before + j.after)
    max_rows = n_high // j.row_repeat * j.row_repeat
    if max_rows < n_low or max_rows < j.row_repeat:
        raise PlanError("height: row repeat or plain-row reserves exceed available rows; check height tolerance")
    first, spacing = layout(j)
    capacity = max(0, (max_rows - j.after - first) // spacing + 1)
    delta = (b > a) - (b < a)
    # Two distinct shaping lanes need two interior stitches at the narrow end.
    interior = max(j.repeat, 2 if delta else 1)
    a_low = max(a_low, j.edges + interior)
    start_min = j.edges + ceil(F(a_low - j.edges, j.repeat)) * j.repeat
    end_min = max(b_low, j.edges + interior)
    if start_min > a_high or not near(b, end_min, b_high, j.repeat, j.edges):
        raise PlanError("width: no endpoint fits repeat, edges and interior within tolerance; shaped pieces need two interior stitches")
    # End count must retain both endpoint repeat residue and starting parity.
    stride = 2 * j.repeat // gcd(2, j.repeat)
    best_key, best = None, None
    for start in range(start_min, a_high + 1, j.repeat):
        low = max(end_min, start + (2 if delta > 0 else -2 * capacity if delta < 0 else 0))
        high = min(b_high, start + (2 * capacity if delta > 0 else -2 if delta < 0 else 0))
        for end in near(b, low, high, stride, start):
            events = abs(end - start) // 2
            needed = first + (events - 1) * spacing + j.after if events else n_low
            for rows in near(n, max(n_low, needed), max_rows, j.row_repeat):
                ea, eb = abs(start - a), abs(end - b)
                key = (ea + eb, max(ea, eb), abs(rows - n), start, end, rows)
                if best_key is None or key < best_key:
                    best_key, best = key, (start, end, rows, events)
    if best is None:
        raise PlanError(f"no reachable endpoints: paired shaping, direction and row-side rules allow at most "
                        f"{capacity} events; increase tolerances, allow more shaping rows, or revise the repeat")
    start, end, rows, events = best
    slots = max(0, (rows - j.after - first) // spacing + 1)
    # Place events at evenly distributed slot midpoints. Uniqueness follows from slots >= events.
    actions = []
    for i in range(events):
        row = first + ((2 * i + 1) * slots // (2 * events)) * spacing
        actions.append({"row": row, "delta": delta * 2, "stitches_after": start + delta * 2 * (i + 1)})
    dims = {}
    for key, wanted, actual in (("start_width", j.start, start / sd),
                                ("end_width", j.end, end / sd), ("height", j.height, rows / rd)):
        dims[key] = {"target": str(wanted), "actual": str(actual), "error": str(actual - wanted)}
    return {"start_stitches": start, "end_stitches": end, "rows": rows, "events": actions,
            "unit": j.unit, "dimensions": dims}


def pretty(value, signed=False):
    f = F(value)
    return f"{float(f):+0.3f}" if signed else f"{float(f):0.3f}"


def side(j, row):
    return j.first_side if row % 2 else ("WS" if j.first_side == "RS" else "RS")


def card(j, p):
    lines = [j.name, f"Start with {p['start_stitches']} stitches; work {p['rows']} rows. "
             f"Finish with {p['end_stitches']} stitches.",
             f"Blocked gauge per {j.unit}: {pretty(j.stitch_density)} stitches, {pretty(j.row_density)} rows.",
             f"At each endpoint: whole repeats of {j.repeat} stitches + {j.edges} total edge stitches.",
             f"Row 1 is {j.first_side}. Shape on {j.shape_on}; reserve {j.before} plain rows before "
             f"and {j.after} after shaping.", "",
             f"Measurement ({j.unit})      target     actual     error"]
    for label, vals in p["dimensions"].items():
        lines.append(f"{label:<20}{pretty(vals['target']):>8}{pretty(vals['actual']):>11}"
                     f"{pretty(vals['error'], True):>10}")
    lines.extend(["", "Shaping rows (all other rows: work even)"])
    if not p["events"]:
        lines.append("Work even throughout.")
    for e in p["events"]:
        op = "increase" if e["delta"] > 0 else "decrease"
        lines.append(f"Row {e['row']:>4}  {side(j, e['row'])}  {op} 1 at each end"
                     f"  -> {e['stitches_after']} stitches")
    lines.append(f"End of row {p['rows']} ({side(j, p['rows'])}): check {p['end_stitches']} stitches.")
    return "\n".join(lines) + "\n"


def chart(j, p):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("row", "side", "action", "delta", "stitches_after"))
    events = {e["row"]: e["delta"] for e in p["events"]}
    count = p["start_stitches"]
    for row in range(1, p["rows"] + 1):
        change = events.get(row, 0)
        count += change
        action = {2: "increase 1 each end", -2: "decrease 1 each end", 0: "work even"}[change]
        writer.writerow((row, side(j, row), action, change, count))
    return buffer.getvalue()


def unique_items(items):
    result = {}
    for key, value in items:
        if key in result:
            raise PlanError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def render(path, mode, out_format):
    with Path(path).open("rb") as stream:
        content = stream.read(4_000_001)
    if len(content) > 4_000_000:
        raise PlanError("input exceeds 4 MB")
    raw = json.loads(content.decode("utf-8"), parse_float=str, object_pairs_hook=unique_items)
    if mode == "open":
        fields(raw, ("format", "design", "result"), "saved plan")
        if raw["format"] != FORMAT:
            raise PlanError("unrecognised plan format")
        design = raw["design"]
    else:
        design = raw
    j = parse(design)
    result = solve(j)
    if mode == "open" and json.dumps(result, sort_keys=True) != json.dumps(raw["result"], sort_keys=True):
        raise PlanError("saved result does not match its design; regenerate with plan")
    if out_format == "text":
        return card(j, result)
    if out_format == "csv":
        return chart(j, result)
    return json.dumps({"format": FORMAT, "design": design, "result": result},
                      ensure_ascii=False, indent=2) + "\n"


def write_new(path, content, force):
    # Unique temp in destination directory. link() publishes only when destination
    # is absent; replace() is atomic when the caller explicitly permits overwrite.
    target = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=target.parent,
                                     prefix=".yarn-grade-", delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(content)
            tmp.close()
            if force:
                os.replace(name, target)
            else:
                try:
                    os.link(name, target)
                except FileExistsError:
                    raise PlanError(f"output already exists: {target}; choose another name or use --force") from None
        finally:
            Path(name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("plan", "convert a design"), ("open", "verify and reopen an exported JSON plan")):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("input", help="UTF-8 JSON file")
        cmd.add_argument("--format", choices=("text", "csv", "json"), default="text")
        cmd.add_argument("-o", "--output", help="write to a file (default: stdout)")
        cmd.add_argument("--force", action="store_true", help="replace an existing output")
    args = parser.parse_args(argv)
    try:
        if args.output and Path(args.output).resolve() == Path(args.input).resolve():
            raise PlanError("choose an output path different from the input")
        output = render(args.input, args.command, args.format)
        if args.output:
            write_new(args.output, output, args.force)
        else:
            sys.stdout.write(output)
    except (ValueError, OSError, RecursionError) as error:
        print(f"yarn-grade: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
