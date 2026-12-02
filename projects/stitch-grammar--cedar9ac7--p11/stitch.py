#!/usr/bin/env python3
"""Compile flat, right-hand knitting instructions to loop ancestry and an action chart."""
import argparse
import json
import re
import sys
import tempfile
import textwrap
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

LIMIT = 4096
TOTAL = 200_000
SIZE = 524_288
OPS = {"K": (1, 1), "P": (1, 1), "YO": (0, 1), "KFB": (1, 2),
       "K2TOG": (2, 1), "SSK": (2, 1)}


class PatternError(ValueError):
    def __init__(self, line, column, message):
        super().__init__(message)
        self.line = line
        self.column = column


@dataclass(frozen=True)
class Atom:
    operation: str
    count: int
    column: int


@dataclass(frozen=True)
class Group:
    items: tuple
    count: int | None
    column: int


def number(s, line, column):
    if not re.fullmatch(r"[0-9]{1,5}", s):
        raise PatternError(line, column, f"expected a number in range 1..{LIMIT}")
    value = int(s)
    if not 1 <= value <= LIMIT:
        raise PatternError(line, column, f"number outside the supported range (maximum {LIMIT})")
    return value


class Parser:
    def __init__(self, source, line, start):
        self.line = line
        self.tokens = [(m.group(), start + m.start())
                       for m in re.finditer(r"[A-Za-z0-9]+|[^\s]", source)]
        self.tokens.append(("", start + len(source)))
        self.index = 0

    def peek(self):
        return self.tokens[self.index]

    def take(self):
        token = self.peek()
        self.index += 1
        return token

    def sequence(self, depth=0):
        if depth > 12:
            raise PatternError(self.line, self.peek()[1], "repeat nesting exceeds 12")
        items = []
        while True:
            token, col = self.peek()
            if token in ("", "]", ","):
                raise PatternError(self.line, col, "expected a stitch or a repeat group")
            self.take()
            if token == "[":
                children = self.sequence(depth + 1)
                if self.peek()[0] != "]":
                    raise PatternError(self.line, self.peek()[1], "expected closing ]")
                self.take()
                repeat, at = self.peek()
                if repeat == "*":
                    if depth:
                        raise PatternError(self.line, at, "a fill group must be at the top level of its row")
                    count = None
                elif re.fullmatch(r"[xX][0-9]+", repeat):
                    count = number(repeat[1:], self.line, at)
                else:
                    raise PatternError(self.line, at, "expected xN or * after ]")
                self.take()
                items.append(Group(children, count, col))
            else:
                code = token.upper()
                run = re.fullmatch(r"([KP])([0-9]+)", code)
                if run:
                    items.append(Atom(run[1], number(run[2], self.line, col), col))
                elif code in OPS:
                    items.append(Atom(code, 1, col))
                else:
                    raise PatternError(self.line, col, f"unknown stitch {token!r}")
            token, col = self.peek()
            if token == "" or (depth and token == "]"):
                return tuple(items)
            if token != ",":
                raise PatternError(self.line, col, "expected a comma between instructions")
            self.take()


def input_cost(item):
    if isinstance(item, Group):
        return item.count * sum(input_cost(child) for child in item.items)
    return item.count * OPS[item.operation][0]


def resolve_fill(items, available, line):
    fills = [i for i, item in enumerate(items) if item.count is None]
    if not fills:
        return items, None
    if len(fills) > 1:
        raise PatternError(line, items[fills[1]].column, "only one fill is permitted per row")
    index = fills[0]
    fill = items[index]
    fixed = sum(input_cost(item) for i, item in enumerate(items) if i != index)
    stride = sum(input_cost(item) for item in fill.items)
    if not stride:
        raise PatternError(line, fill.column, "fill consumes no old stitches; use a fixed repeat xN")
    if fixed > available:
        raise PatternError(line, fill.column, f"fixed instructions need {fixed} stitches, but row starts with {available}")
    count, remainder = divmod(available - fixed, stride)
    if remainder:
        raise PatternError(line, fill.column, f"fill has {available-fixed} old stitches in groups of {stride}, remainder {remainder}")
    resolved = Group(fill.items, count, fill.column)
    return items[:index] + (resolved,) + items[index+1:], count


def expand(items, context=()):
    for item in items:
        for i in range(item.count):
            if isinstance(item, Group):
                yield from expand(item.items, context + (f"iteration {i+1}/{item.count}",))
            else:
                yield item, context


@dataclass
class Row:
    index: int
    side: str
    before: int
    live: list
    groups: list
    fill_count: int | None


@dataclass
class Fabric:
    cast: int
    rows: list
    nodes: dict

    def lineage(self, target):
        if target not in self.nodes:
            raise ValueError(f"unknown loop {target!r}; coordinates are row:column from the left of the chart")
        stack = [target]
        selected = {}
        origins = []
        while stack:
            key = stack.pop()
            if key in selected:
                continue
            node = self.nodes[key]
            selected[key] = node
            if node["parents"]:
                stack.extend(node["parents"])
            else:
                origins.append(key)
        def coordinate(key):
            return tuple(map(int, key.split(":")))
        return {"target": target, "origins": sorted(origins, key=coordinate),
                "nodes": {key: selected[key] for key in sorted(selected, key=coordinate)}}


def work_row(index, side, live, items, expected, line, end, budget):
    previous = live[::-1] if side == "RS" else live
    cursor = 0
    groups = []
    new_loops = []
    items, fill_count = resolve_fill(items, len(live), line)
    for atom, context in expand(items):
        used, made = OPS[atom.operation]
        remaining = len(previous) - cursor
        if used > remaining:
            location = ", ".join(context)
            detail = f" ({location})" if location else ""
            raise PatternError(line, atom.column, f"{atom.operation} needs {used} live stitches, {remaining} left{detail}")
        if len(new_loops) + made > min(LIMIT, budget):
            raise PatternError(line, atom.column, "compiled loop budget exceeded")
        parents = previous[cursor:cursor + used]
        cursor += used
        groups.append((atom.operation, made))
        for _ in range(made):
            new_loops.append({"operation": atom.operation, "parents": parents,
                              "line": line, "column": atom.column})
    if cursor != len(previous):
        raise PatternError(line, end, f"row leaves {len(previous) - cursor} live stitches unworked")
    if expected is not None and expected[0] != len(new_loops):
        raise PatternError(line, expected[1], f"declared {expected[0]} stitches, produced {len(new_loops)}")
    if side == "RS":
        new_loops.reverse()
        groups.reverse()
    keys = [f"{index}:{i}" for i in range(1, len(new_loops) + 1)]
    return Row(index, side, len(live), keys, groups, fill_count), dict(zip(keys, new_loops))


def compile_pattern(source):
    fabric = None
    live = []
    for line, raw in enumerate(source.splitlines(), 1):
        content = raw.partition("#")[0].rstrip()
        if not content.strip():
            continue
        start = len(content) - len(content.lstrip()) + 1
        if fabric is None:
            match = re.fullmatch(r"\s*CO\s+([0-9]+)", content, re.I)
            if not match:
                raise PatternError(line, start, "start the pattern with CO N")
            cast = number(match[1], line, match.start(1) + 1)
            live = [f"0:{n}" for n in range(1, cast+1)]
            nodes = {key: {"operation": "CO", "parents": [], "line": line, "column": start} for key in live}
            fabric = Fabric(cast, [], nodes)
            continue
        header = re.match(r"\s*([0-9]+)\s+(RS|WS)\s*:", content, re.I)
        if not header:
            raise PatternError(line, start, "expected row number and RS or WS, followed by ':'")
        index = number(header[1], line, header.start(1) + 1)
        side = header[2].upper()
        desired = len(fabric.rows) + 1
        if index != desired:
            raise PatternError(line, start, f"expected row {desired}")
        if side != ("RS" if index % 2 else "WS"):
            raise PatternError(line, header.start(2) + 1, "flat rows alternate RS then WS")
        body, arrow, count = content[header.end():].partition("=>")
        expected = None
        if arrow:
            col = header.end() + len(body) + 3 + len(count) - len(count.lstrip())
            expected = number(count.strip(), line, col), col
        items = Parser(body, line, header.end()+1).sequence()
        row, new_nodes = work_row(index, side, live, items, expected, line,
                                  header.end() + len(body.rstrip()) + 1, TOTAL - len(fabric.nodes))
        fabric.rows.append(row)
        fabric.nodes.update(new_nodes)
        live = row.live
    if fabric is None or not fabric.rows:
        raise PatternError(len(source.splitlines()) + 1, 1, "a cast-on and at least one worked row are required")
    return fabric


def draw(fabric, title):
    cell, step = 44, 40
    widest = max([fabric.cast] + [len(row.live) for row in fabric.rows])
    grid_width = cell * widest
    width = max(780, grid_width + 220)
    left = (width - grid_width) / 2
    # Use a conservative per-character width and reserve vertical space before the grid.
    # Wide script fallback glyphs may occupy a full em even in a monospace face.
    title = "".join(" " if unicodedata.category(ch) in ("Cc", "Cs") or ch in "\ufffe\uffff" else ch for ch in title)
    max_advance = 31 if any(unicodedata.east_asian_width(ch) in ("W", "F") for ch in title) else 19
    lines = textwrap.wrap(title, width=(width - 72) // max_advance, break_on_hyphens=False) or ["Pattern"]
    extra_height = (len(lines) - 1) * 32
    bottom = 120 + extra_height + len(fabric.rows) * step
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                      width=str(width), height=str(bottom + 124),
                      viewBox=f"0 0 {width} {bottom+124}", role="img")
    ET.SubElement(root, "title").text = f"{title} — flat knitting action chart"
    ET.SubElement(root, "desc").text = "Read row 1 at the bottom. Boxes name operations in working-side terms."
    def rect(parent, x, y, w, h, fill, stroke="none"):
        ET.SubElement(parent, "rect", x=str(x), y=str(y), width=str(w), height=str(h), fill=fill, stroke=stroke)
    def label(parent, x, y, text, size=15, color="#203d3b", anchor="start", weight="normal"):
        element = ET.SubElement(parent, "text", x=str(x), y=str(y), fill=color,
                      attrib={"font-family":"sans-serif", "font-size":str(size), "text-anchor":anchor,
                              "font-weight":weight})
        element.text = text
        return element
    rect(root, 0, 0, width, bottom + 124, "#faf9f2")
    for i, line in enumerate(lines):
        heading = label(root, 36, 42 + 32*i, line, 26, weight="bold")
        heading.set("data-role", "title")
        heading.set("font-family", "monospace")
    label(root, 36, 72 + extra_height, f"Flat knitting    /    Cast on {fabric.cast}    /    {len(fabric.rows)} rows")
    palette = {"K": "#f9f7ed", "P": "#ddede9", "YO": "#fbd6a0", "KFB": "#c9e2c4",
               "K2TOG": "#d5d4e9", "SSK": "#d5d4e9"}
    for row in fabric.rows:
        y = bottom - row.index * step
        start = left + (widest - len(row.live)) * cell / 2
        label(root, start - 10 if row.side == "WS" else start + len(row.live)*cell + 10, y+25,
              f"{row.index} {row.side} {'→' if row.side == 'WS' else '←'}",
              14, anchor="end" if row.side == "WS" else "start", weight="bold")
        col = 1
        for op, span in row.groups:
            columns = str(col) if span == 1 else f"{col}-{col+span-1}"
            group = ET.SubElement(root, "g", attrib={"data-op":op, "data-row":str(row.index), "data-cols":columns})
            ET.SubElement(group, "title").text = f"Row {row.index}, column {columns} · {op}"
            x = start + (col - 1)*cell
            rect(group, x, y, span*cell, step, palette[op], "#617673")
            label(group, x+span*cell/2, y+25, op, 12, anchor="middle", weight="bold")
            col += span
    label(root, 36, bottom+32, "Start at row 1. Follow each arrow. Work the named action once per box.", 16, weight="bold")
    label(root, 36, bottom+58, "K knit    ·    P purl    ·    YO yarn over    ·    KFB knit front and back (one wide box = 2 new loops)", 14)
    label(root, 36, bottom+82, "K2TOG knit two together    ·    SSK slip, slip, knit    ·    Outer blank space is outside the row.", 14)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("check", "print each row's live-stitch ledger"),
                            ("trace", "print a loop's ancestor graph as JSON"), ("chart", "write a printable SVG")]:
        sub = subs.add_parser(name, help=help_text)
        sub.add_argument("pattern", type=Path)
        if name == "trace":
            sub.add_argument("coordinate", help="row:column, numbered from the left on the chart")
        if name == "chart":
            sub.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    source = ""
    try:
        with args.pattern.open("rb") as stream:
            data = stream.read(SIZE + 1)
        if len(data) > SIZE:
            raise ValueError(f"source exceeds {SIZE} bytes")
        source = data.decode("utf-8-sig")
        fabric = compile_pattern(source)
        if args.command == "check":
            print(f"Cast on {fabric.cast}  |  {len(fabric.rows)} flat rows")
            for row in fabric.rows:
                fill_note = "" if row.fill_count is None else f"   fill ×{row.fill_count}"
                print(f"Row {row.index:>3} {row.side}   {row.before} -> {len(row.live)}   ({len(row.live)-row.before:+d}){fill_note}")
        elif args.command == "trace":
            print(json.dumps(fabric.lineage(args.coordinate), indent=2, ensure_ascii=False))
        else:
            if args.pattern.resolve() == args.output.resolve():
                raise ValueError("choose an output path distinct from the pattern")
            payload = draw(fabric, args.pattern.stem)
            with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
                path = Path(tmp.name)
                try:
                    tmp.write(payload)
                    tmp.close()
                    path.replace(args.output)
                finally:
                    path.unlink(missing_ok=True)
            print(args.output)
    except PatternError as exc:
        lines = source.splitlines()
        line = lines[exc.line - 1] if exc.line <= len(lines) else ""
        print(f"{args.pattern}:{exc.line}:{exc.column}: {exc}\n{line.expandtabs()}\n{' ' * len(line[:exc.column-1].expandtabs())}^", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
