#!/usr/bin/env python3
"""Plan a colour-pooling swatch from the measured lengths of a repeating yarn."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from html import escape
import io
import json
from math import floor, lcm
import os
from pathlib import Path
import re
import sys
import tempfile
import textwrap

FORMAT = "yarn-pooling/1"


class PlanError(ValueError):
    pass


def fields(obj, keys, label):
    if not isinstance(obj, dict):
        raise PlanError(f"{label} must be an object")
    missing, extra = sorted(set(keys) - obj.keys()), sorted(obj.keys() - set(keys))
    if missing or extra:
        raise PlanError(f"{label}: missing {missing}, unexpected {extra}")


def choice(value, options, label):
    if not isinstance(value, str) or value not in options:
        raise PlanError(f"{label} must be one of {', '.join(options)}")
    return value


def decimal(v, label, allow_zero=False):
    if type(v) not in (int, float, str) or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6})?", str(v)):
        raise PlanError(f"{label} needs a nonnegative decimal up to six places")
    n = F(str(v))
    if not allow_zero and n == 0:
        raise PlanError(f"{label} must be positive")
    return n


def integer(v, low, high, label):
    if type(v) is not int or not low <= v <= high:
        raise PlanError(f"{label} must be an integer {low} through {high}")
    return v


def title(v, limit, label):
    if type(v) is not str or not v.strip() or not v.isprintable() or len(v) > limit:
        raise PlanError(f"{label} must be printable text, up to {limit} characters")
    return v


@dataclass(frozen=True)
class Job:
    name: str
    unit: str
    palette: dict
    runs: tuple
    use: F
    offset: F
    turn: F
    variation: F
    mode: str
    first_from: str
    rows: int
    low: int
    high: int
    shift: int


def parse(raw):
    fields(raw, ("name", "unit", "palette", "runs", "swatch", "first_offset", "between_rows",
                 "variation_pct", "mode", "first_from", "rows", "widths", "shift"), "design")
    name = title(raw["name"], 72, "name")
    unit = choice(raw["unit"], ("cm", "in", "st"), "unit")
    palette = raw["palette"]
    if not isinstance(palette, dict) or not 2 <= len(palette) <= 12:
        raise PlanError("palette needs 2–12 symbols")
    for symbol, entry in palette.items():
        if not re.fullmatch("[A-Z]", symbol):
            raise PlanError("palette keys must be single capital letters")
        fields(entry, ("name", "hex"), "palette entry")
        title(entry["name"], 24, "colour name")
        if type(entry["hex"]) is not str or not re.fullmatch("#[a-fA-F0-9]{6}", entry["hex"]):
            raise PlanError("colour hex must be #RRGGBB")
    if not isinstance(raw["runs"], list) or not 2 <= len(raw["runs"]) <= 64:
        raise PlanError("runs needs 2–64 ordered dye runs")
    runs = []
    for item in raw["runs"]:
        if not isinstance(item, list) or len(item) != 2:
            raise PlanError("each run is [symbol, length]")
        code, length = item
        runs.append((choice(code, palette, "run symbol"), decimal(length, "run length")))
    if {c for c, _ in runs} != palette.keys():
        raise PlanError("each palette symbol must occur in the dye repeat")
    swatch = raw["swatch"]
    fields(swatch, ("length", "stitches"), "swatch")
    use = decimal(swatch["length"], "swatch.length") / integer(swatch["stitches"], 1, 100000, "swatch.stitches")
    offset = decimal(raw["first_offset"], "first_offset", True)
    turn = decimal(raw["between_rows"], "between_rows", True)
    variation = decimal(raw["variation_pct"], "variation_pct", True)
    if variation >= 100:
        raise PlanError("variation_pct must be below 100")
    mode = choice(raw["mode"], ("flat", "round"), "mode")
    direction = choice(raw["first_from"], ("left", "right"), "first_from")
    rows = integer(raw["rows"], 2, 200, "rows")
    widths = raw["widths"]
    if not isinstance(widths, list) or len(widths) != 2:
        raise PlanError("widths must be [smallest, largest]")
    lo = integer(widths[0], 2, 400, "minimum width")
    hi = integer(widths[1], lo, 400, "maximum width")
    shift = integer(raw["shift"], 1-lo, lo-1, "shift")
    scenarios = 3 if variation else 1
    if scenarios * rows * (lo + hi) * (hi - lo + 1) // 2 > 4_000_000:
        raise PlanError("search exceeds 4 million stitch evaluations; narrow widths or reduce rows")
    return Job(name, unit, palette, tuple(runs), use, offset, turn, variation, mode,
               direction, rows, lo, hi, shift)


class Yarn:
    """Use common integer ticks; midpoint lookups keep a half tick exactly."""
    def __init__(self, job, use):
        lengths = [size for _, size in job.runs]
        scale = lcm(*(v.denominator for v in [*lengths, use, job.offset, job.turn]))
        self.use, self.offset, self.turn = (int(scale * v) for v in (use, job.offset, job.turn))
        self.ends, self.boundaries, self.symbols = [], [], []
        end = 0
        for idx, (code, size) in enumerate(job.runs):
            end += int(scale * size)
            self.ends.append(end * 2)
            self.symbols.append(code)
            if code != job.runs[(idx + 1) % len(job.runs)][0]:
                self.boundaries.append(end)
        self.period = end

    def samples(self, width, rows, details=False):
        out = []
        for r in range(rows):
            pos = (self.offset + r * (width * self.use + self.turn)) % self.period
            cells = []
            for _ in range(width):
                colour = self.symbols[bisect_right(self.ends, (2*pos + self.use) % (2*self.period))]
                if details:
                    k = bisect_right(self.boundaries, pos)
                    next_change = (self.boundaries[k] if k < len(self.boundaries)
                                   else self.period + self.boundaries[0])
                    cells.append((colour, next_change < pos + self.use))
                else:
                    cells.append(colour)
                pos = (pos + self.use) % self.period
            out.append(cells)
        return out


def from_right(j, r):
    """r is zero-based, physical columns always increase from the left."""
    return (j.first_from == "right") != (j.mode == "flat" and r % 2 == 1)


def fabric(j, yarn, w, details=False):
    rows = yarn.samples(w, j.rows, details)
    for r, cells in enumerate(rows):
        if from_right(j, r):
            cells.reverse()
    return rows


def compare(rows, j, w):
    shift = j.shift
    if j.mode == "round":
        indices = [(c, (c + shift) % w) for c in range(w)]
    else:
        indices = [(c, c + shift) for c in range(max(0, -shift), min(w, w-shift))]
    matches = sum(low[a] == high[b] for low, high in zip(rows, rows[1:]) for a, b in indices)
    return F(matches, len(indices) * (j.rows - 1))


def yarns(j):
    return {key: Yarn(j, j.use * (1 + sign * j.variation / 100))
            for key, sign in (("nominal", 0), ("less", -1), ("more", 1)) if sign == 0 or j.variation}


def solve(j, chosen=None):
    ys = yarns(j)
    ranked = []
    for w in range(j.low, j.high+1):
        scores = {key: compare(fabric(j, yarn, w), j, w) for key, yarn in ys.items()}
        ranked.append((min(scores.values()), scores["nominal"], w, scores))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2]))
    width = ranked[0][2] if chosen is None else integer(chosen, j.low, j.high, "selected width")
    result = {"width": width, "ranking": [
        {"width": w, "lowest": str(worst), **{k: str(v) for k,v in scores.items()}}
        for worst, base, w, scores in ranked]}
    grid = fabric(j, ys["nominal"], width, True)
    variants = {k: fabric(j, yarn, width) for k,yarn in ys.items() if k != "nominal"}
    return result, grid, variants


def percent(s):
    return f"{float(F(s))*100:.2f}%"


def summary(j, result, grid, variants):
    w = result["width"]
    lines = [j.name, f"{j.mode.title()} swatch · {w} stitches × {j.rows} rows · row 1 starts at the {j.first_from}",
             f"Dye repeat {float(sum(n for _, n in j.runs)):g} {j.unit}; "
             f"per stitch {float(j.use):g} {j.unit}; after each row {float(j.turn):g} {j.unit}.",
             f"After casting on, begin row 1 at offset {float(j.offset):g} {j.unit} "
             f"from the first dye run; compare at shift {j.shift:+d} columns.",
             "", "Rank  Width  Lowest tested   Nominal   Less yarn   More yarn"]
    for rank, rec in enumerate(result["ranking"], 1):
        if rank > 8 and rec["width"] != w:
            continue
        lines.append(f"{rank:>4}  {rec['width']:>5}  {percent(rec['lowest']):>13}  {percent(rec['nominal']):>8}"
                     f"  {percent(rec['less']) if 'less' in rec else '—':>10}"
                     f"  {percent(rec['more']) if 'more' in rec else '—':>10}" + ("  *" if rec["width"] == w else ""))
    splits = sum(split for row in grid for _, split in row)
    uncertain = sum(any(g[r][c] != code for g in variants.values()) for r, row in enumerate(grid)
                    for c, (code, _) in enumerate(row))
    lines += ["", f"{splits}/{w*j.rows} stitches cross a dye boundary. "
              f"{uncertain}/{w*j.rows} change midpoint colour in the tested ±{float(j.variation):g}% scenarios.",
              "Front view, first rows. Columns run left to right; row 1 is at the bottom."]
    for r in reversed(range(min(8, j.rows))):
        keys = "".join(k for k, _ in grid[r][:72]) + ("…" if w > 72 else "")
        lines.append(f"{r+1:>3}  {keys}  {'←' if from_right(j,r) else '→'}")
    lines.append("   " + "   ".join(f"{k} {v['name']}" for k,v in j.palette.items()))
    return "\n".join(lines) + "\n"


def table(j, w, grid, variants):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("row", "column_from_left", "stitch_in_work_order", "midpoint_colour",
                     "crosses_boundary", "less_yarn_colour", "more_yarn_colour"))
    for r, row in enumerate(grid):
        for c, (key, split) in enumerate(row):
            writer.writerow((r+1, c+1, w-c if from_right(j,r) else c+1, key, int(split),
                             variants["less"][r][c] if variants else key, variants["more"][r][c] if variants else key))
    return out.getvalue()


def swatch_svg(j, result, grid, variants):
    w = result["width"]
    cell = max(7, min(18, 880 // w))
    rh, left, top = cell, 54, 108
    plot_w, plot_h = cell*w, rh*j.rows
    width = max(754, plot_w + left + 34)
    available = width - left - 30
    title_lines = textwrap.wrap(j.name, width=max(1, available // 22))
    extra = (len(title_lines)-1)*25
    top += extra
    y0 = top + plot_h
    legend_cell = max(212, 40 + 15 * (3 + max(len(e["name"]) for e in j.palette.values())))
    legend_cols = max(1, min(3, available // legend_cell))
    legend_rows = (len(j.palette) + legend_cols - 1) // legend_cols
    height = y0 + 124 + 24 * legend_rows
    selected = next(item for item in result["ranking"] if item["width"] == w)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
             f'<title>{escape(j.name)} — pooling chart</title>',
             '<desc>Front view from row one at the bottom. A slash marks a stitch crossing a dye boundary. '
             'A dot marks a change of midpoint colour in a tested yarn-use scenario.</desc>',
             '<rect width="100%" height="100%" fill="#faf8f2"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#252b28">']
    def label(x, y, value, size=13, anchor="start", weight=400):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
                     f'font-weight="{weight}">{escape(str(value))}</text>')
    for i, line in enumerate(title_lines):
        label(left, 32+i*25, line, 20, weight=600)
    label(left, 57+extra, f'{j.mode.title()} · {w} stitches × {j.rows} rows · row 1 starts at the {j.first_from} · drift target {j.shift:+d}')
    label(left, 80+extra, f'Nominal alignment {percent(selected["nominal"])}   /   Lowest tested {percent(selected["lowest"])}   /   Use ±{float(j.variation):g}%')
    for r, row in enumerate(grid):
        y = y0 - (r+1)*rh
        start = 0
        while start < w:
            code = row[start][0]
            end = start+1
            while end < w and row[end][0] == code:
                end += 1
            parts.append(f'<rect x="{left+start*cell}" y="{y}" width="{(end-start)*cell}" '
                         f'height="{rh}" fill="{j.palette[code]["hex"]}"/>')
            start = end
        for c,(key,split) in enumerate(row):
            x = left + c*cell
            if split:
                parts.append(f'<path d="M{x+1} {y+rh-2}l{cell-3} -{rh-4}" stroke="#262a28" stroke-width="2"/>'
                             f'<path d="M{x+1} {y+rh-2}l{cell-3} -{rh-4}" stroke="#fff" stroke-width="0.9"/>')
            if any(v[r][c] != key for v in variants.values()):
                parts.append(f'<circle cx="{x+cell/2:g}" cy="{y+rh/2:g}" r="{max(1.6,cell/6):g}" fill="#171e1b" stroke="#fff" stroke-width="0.7"/>')
        if r == 0 or (r+1) % (10 if rh < 13 else 5) == 0:
            label(left-7, y+rh*0.8, r+1, min(12,rh+1), "end")
    for c in range(0,w,10 if cell >= 10 else 20):
        parts.append(f'<path d="M{left+c*cell} {top}v{plot_h}" stroke="#fff" opacity="0.23"/>')
        label(left+c*cell, y0+18, c+1, 11)
    label(left,y0+45,"Columns from left  ·  row 1 at bottom  ·  slash = dye boundary  ·  dot = tension-sensitive")
    for i,(key, entry) in enumerate(j.palette.items()):
        x, y = left + (i % legend_cols)*legend_cell, y0 + 69 + (i // legend_cols)*24
        parts.append(f'<rect x="{x}" y="{y-11}" width="16" height="12" fill="{entry["hex"]}"/>')
        label(x+22,y,f'{key}  {entry["name"]}')
    label(left,y0+83+legend_rows*24, f'First stitch offset {float(j.offset):g} {j.unit}   /   use {float(j.use):g} {j.unit} per stitch   /   between rows {float(j.turn):g} {j.unit}')
    return "".join(parts) + "</g></svg>\n"


def unique(items):
    result = {}
    for k,v in items:
        if k in result:
            raise PlanError(f"duplicate JSON field: {k}")
        result[k] = v
    return result


def load(path):
    with Path(path).open("rb") as stream:
        b = stream.read(1_000_001)
    if len(b) > 1_000_000:
        raise PlanError("input exceeds 1 MB")
    return json.loads(b.decode("utf-8"), parse_float=str, object_pairs_hook=unique)


def project(path, mode, chosen=None):
    raw = load(path)
    design = raw
    if mode == "open":
        fields(raw, ("format","design","result"), "saved project")
        if raw["format"] != FORMAT or not isinstance(raw["result"],dict) or "width" not in raw["result"]:
            raise PlanError("unrecognised or incomplete saved project")
        chosen = raw["result"]["width"]
        design = raw["design"]
    j = parse(design)
    result, grid, variants = solve(j, chosen)
    if mode == "open" and json.dumps(raw["result"],sort_keys=True) != json.dumps(result,sort_keys=True):
        raise PlanError("saved result differs from recalculation; re-run plan on the design")
    return design, j, result, grid, variants


def render(path, mode, fmt, chosen=None):
    design, j, result, grid, variants = project(path, mode, chosen)
    if fmt == "json":
        return json.dumps({"format":FORMAT,"design":design,"result":result},ensure_ascii=False,indent=2)+"\n"
    if fmt == "csv":
        return table(j,result["width"],grid,variants)
    if fmt == "svg":
        return swatch_svg(j,result,grid,variants)
    return summary(j,result,grid,variants)


def observations(path, j, width):
    with Path(path).open("rb") as stream:
        data = stream.read(100001)
    if len(data) > 100000:
        raise PlanError("observation file exceeds 100 kB")
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != ["row", "column_from_left", "colour"]:
        raise PlanError("observation header must be row,column_from_left,colour")
    seen = {}
    for n, fields_ in enumerate(reader, 2):
        if len(fields_) != 3:
            raise PlanError(f"observation line {n} needs 3 fields")
        r, c, key = fields_
        if not r.isascii() or not r.isdigit() or not c.isascii() or not c.isdigit():
            raise PlanError(f"line {n}: row and column must be positive integers")
        point = (integer(int(r), 1, j.rows, "observed row"), integer(int(c), 1, width, "observed column"))
        choice(key, j.palette, "observed colour")
        if point in seen:
            raise PlanError(f"repeated observation at row {r}, column {c}")
        seen[point] = key
        if len(seen) > 500:
            raise PlanError("use at most 500 observation points")
    if not seen:
        raise PlanError("supply at least one observed midpoint colour")
    return seen


def compatible(j, width, seen):
    """Intersect physical yarn-use intervals. Lower ends are always included."""
    period = sum(size for _, size in j.runs)
    bands = {key: [] for key in j.palette}
    a = F(0)
    for key, size in j.runs:
        bands[key].append((a, a+size))
        a += size
    region = [(j.use*(1-j.variation/100), j.use*(1+j.variation/100), True)]
    nominal_matches, first_conflict, visited = 0, None, 0
    for (row,col), key in seen.items():
        r, c = row-1, col-1
        idx = width-c-1 if from_right(j,r) else c
        intercept = j.offset + r*j.turn
        factor = F(2*(r*width+idx)+1,2)
        phase = (intercept + factor*j.use) % period
        nominal_matches += any(lo <= phase < hi for lo,hi in bands[key])
        if not region:
            continue
        possible = []
        for lo, hi, closed in region:
            first = floor((intercept+factor*lo)/period)
            last = floor((intercept+factor*hi)/period)
            visited += (last-first+1)*len(bands[key])
            if visited > 150000:
                raise PlanError("calibration spans too many dye cycles; narrow variation_pct or use earlier observations")
            for repeat in range(first,last+1):
                for left,right in bands[key]:
                    start = (repeat*period+left-intercept)/factor
                    stop = (repeat*period+right-intercept)/factor
                    x, y = max(lo,start), min(hi,stop)
                    end_closed = closed and hi < stop
                    if x < y or (x==y and end_closed and start <= x):
                        if possible and possible[-1][1] == x:
                            possible[-1] = (possible[-1][0], y, end_closed)
                        else:
                            possible.append((x,y,end_closed))
        if not possible:
            first_conflict = {"row":row,"column_from_left":col,"colour":key}
        region = possible
    return {"unit":j.unit, "width":width, "observations":len(seen), "nominal_matches":nominal_matches,
            "nominal_use":str(j.use), "first_conflict":first_conflict,
            "compatible_use":[{"from":str(a),"to":str(b),"include_to":closed} for a,b,closed in region]}


def fit_output(saved, observed, fmt):
    _, j, p, _, _ = project(saved, "open")
    fit = compatible(j,p["width"],observations(observed,j,p["width"]))
    if fmt == "json":
        return json.dumps(fit,ensure_ascii=False,indent=2)+"\n"
    lines = [f'{j.name} · {p["width"]} stitches', f'Nominal use {float(j.use):g} {j.unit}/stitch '
             f'matches {fit["nominal_matches"]}/{fit["observations"]} observed midpoint colours.',
             f'Compatible constant yarn use within ±{float(j.variation):g}%, holding first offset and between-row use fixed:']
    for interval in fit["compatible_use"][:16]:
        end = "]" if interval["include_to"] else ")"
        lines.append(f'  [{interval["from"]}, {interval["to"]}{end} {j.unit}/stitch '
                     f'(~{float(F(interval["from"])):.6g} to {float(F(interval["to"])):.6g})')
    if len(fit["compatible_use"]) > 16:
        lines.append(f'  {len(fit["compatible_use"])} disjoint intervals total; use --format json to see all.')
    if fit["first_conflict"]:
        c = fit["first_conflict"]
        lines.append(f'  No compatible use. First incompatible addition: row {c["row"]}, '
                     f'column {c["column_from_left"]}, colour {c["colour"]}.')
    return "\n".join(lines)+"\n"


def publish(path, result, force):
    target = Path(path)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",newline="",
                                     dir=target.parent,prefix=".pooling-",delete=False) as tmp:
        try:
            tmp.write(result)
            tmp.close()
            if force:
                os.replace(tmp.name,target)
            else:
                try:
                    os.link(tmp.name,target)
                except FileExistsError:
                    raise PlanError(f"output already exists: {target}; use another path or --force") from None
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    subs = ap.add_subparsers(dest="mode",required=True)
    for mode, blurb in (("plan","rank widths and chart a design"),("open","verify and reopen a saved project")):
        cmd = subs.add_parser(mode,help=blurb)
        cmd.add_argument("file")
        if mode == "plan":
            cmd.add_argument("--width",type=int,help="chart this candidate instead of the best ranked")
        cmd.add_argument("--format",choices=("text","csv","svg","json"),default="text")
        cmd.add_argument("-o","--output")
        cmd.add_argument("--force",action="store_true",help="replace existing output")
    fit = subs.add_parser("fit",help="infer compatible yarn use from front-view swatch observations")
    fit.add_argument("file",help="verified saved project JSON")
    fit.add_argument("observations",help="CSV of row,column_from_left,colour")
    fit.add_argument("--format",choices=("text","json"),default="text")
    fit.add_argument("-o","--output")
    fit.add_argument("--force",action="store_true")
    args = ap.parse_args()
    try:
        inputs = [args.file] + ([args.observations] if args.mode == "fit" else [])
        if args.output and any(Path(args.output).resolve() == Path(p).resolve() for p in inputs):
            raise PlanError("choose an output path different from the input")
        if args.mode == "fit":
            out = fit_output(args.file,args.observations,args.format)
        else:
            out = render(args.file,args.mode,args.format,getattr(args,"width",None))
        if args.output:
            publish(args.output,out,args.force)
        else:
            sys.stdout.write(out)
    except (ValueError,OSError,RecursionError,csv.Error) as e:
        print(f"pooling: {e}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
