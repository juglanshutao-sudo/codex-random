#!/usr/bin/env python3
"""Rasterize an editable dot-grid drawing and tile it into simplex PEF sheets."""
import argparse
import hashlib
from itertools import pairwise
from pathlib import Path
import shutil
import sys
import tempfile
from xml.etree import ElementTree as ET

PEF = "http://www.daisy.org/ns/2008/pef"
DC = "http://purl.org/dc/elements/1.1/"


def line(a, b):
    """Inclusive Bresenham raster with a canonical direction for ties."""
    (x, y), (ex, ey) = sorted((a, b))
    dx, dy = abs(ex - x), -abs(ey - y)
    sx, sy = (1 if x < ex else -1), (1 if y < ey else -1)
    error = dx + dy
    while True:
        yield x, y
        if (x, y) == (ex, ey):
            return
        twice = 2 * error
        if twice >= dy:
            error += dy
            x += sx
        if twice <= dx:
            error += dx
            y += sy


def ring(center, radius):
    cx, cy = center
    x, y, error = radius, 0, 1 - radius
    while y <= x:
        for dx, dy in ((x, y), (y, x)):
            for a in {dx, -dx}:
                for b in {dy, -dy}:
                    yield cx + a, cy + b
        y += 1
        if error < 0:
            error += 2 * y + 1
        else:
            x -= 1
            error += 2 * (y - x) + 1


def shape(op, args, width, height):
    counts = {"point": 2, "line": 4, "box": 4, "ring": 3}
    if op == "path":
        if len(args) < 4 or len(args) % 2:
            raise ValueError("path requires two or more x y pairs")
    elif op not in counts or len(args) != counts[op]:
        raise ValueError(f"unknown command or wrong number of coordinates for {op!r}")
    pairs = list(zip(args[::2], args[1::2]))
    if any(not (0 <= x < width and 0 <= y < height) for x, y in pairs):
        raise ValueError(f"coordinate outside {width} by {height} dot canvas")
    if op == "point":
        return pairs
    if op == "ring":
        (x, y), r = pairs[0], args[2]
        if not 0 <= r <= min(x, y, width - 1 - x, height - 1 - y):
            raise ValueError("ring extends outside canvas or has negative radius")
        return ring((x, y), r)
    if op == "box":
        (x, y), (ex, ey) = pairs
        pairs = [(x, y), (ex, y), (ex, ey), (x, ey), (x, y)]
    return (dot for a, b in pairwise(pairs) for dot in line(a, b))


def load(path):
    if path.stat().st_size > 512_000:
        raise ValueError("recipe exceeds 512,000 bytes")
    raw = path.read_bytes()
    headers = {}
    canvas = None
    for number, row in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        row = row.strip()
        if not row or row.startswith("#"):
            continue
        fields = row.split(maxsplit=1)
        op, tail = fields[0], fields[1] if len(fields) > 1 else ""
        try:
            if op in ("title", "canvas", "sheet"):
                if op in headers or canvas is not None:
                    raise ValueError(f"duplicate or misplaced {op}")
                if op == "title":
                    if not tail or any(ord(c) < 32 or ord(c) in (0xfffe, 0xffff) for c in tail):
                        raise ValueError("title must be printable text")
                    headers[op] = tail
                else:
                    size = tuple(map(int, tail.split()))
                    limit = (1024, 1024) if op == "canvas" else (160, 120)
                    if len(size) != 2 or not all(1 <= n <= m for n, m in zip(size, limit)):
                        raise ValueError(f"{op} requires two positive dimensions up to {limit}")
                    headers[op] = size
                continue
            if headers.keys() != {"canvas", "sheet", "title"}:
                raise ValueError("define title, canvas and sheet before drawing")
            width, height = headers["canvas"]
            if canvas is None:
                canvas = [bytearray(width) for _ in range(height)]
            for x, y in shape(op, list(map(int, tail.split())), width, height):
                canvas[y][x] = 1
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from exc
    if canvas is None:
        raise ValueError("recipe needs a drawing command after title, canvas and sheet")
    return headers, canvas, hashlib.sha256(raw).hexdigest()


def pack(canvas):
    width, height = len(canvas[0]), len(canvas)
    result = []
    for y in range(0, height, 3):
        cells = []
        for x in range(0, width, 2):
            bits = sum(canvas[y+dy][x+dx] << (dx*3 + dy)
                       for dx in range(min(2, width-x))
                       for dy in range(min(3, height-y)))
            cells.append(chr(0x2800 + bits))
        result.append("".join(cells))
    return result


def export(path, out):
    headers, canvas, digest = load(path)
    rows = pack(canvas)
    cols, lines = headers["sheet"]
    across = (len(rows[0]) + cols - 1) // cols
    down = (len(rows) + lines - 1) // lines
    if across * down > 1024:
        raise ValueError("layout exceeds 1024 sheets; enlarge sheet or reduce canvas")
    ET.register_namespace("", PEF)
    ET.register_namespace("dc", DC)
    root = ET.Element(f"{{{PEF}}}pef", version="2008-1")

    def child(parent, name, **attrs):
        return ET.SubElement(parent, f"{{{PEF}}}{name}", attrs)

    meta = child(child(root, "head"), "meta")
    for key, text in (("title", headers["title"]), ("identifier", f"sha256:{digest}"),
                      ("format", "application/x-pef+xml")):
        ET.SubElement(meta, f"{{{DC}}}{key}").text = text
    volume = child(child(root, "body"), "volume", cols=str(cols), rows=str(lines), rowgap="0", duplex="false")
    section = child(volume, "section")
    layout = ["sheet\ttile_column\ttile_row\tfirst_dot_x\tfirst_dot_y\traised_dots"]
    for ty in range(down):
        for tx in range(across):
            page = child(section, "page")
            raised = 0
            for i in range(ty * lines, (ty+1) * lines):
                row = rows[i][tx*cols:(tx+1)*cols] if i < len(rows) else ""
                child(page, "row").text = row.ljust(cols, "⠀")
                raised += sum((ord(ch) - 0x2800).bit_count() for ch in row)
            layout.append(f"{len(layout)}\t{tx+1}\t{ty+1}\t{2*tx*cols}\t{3*ty*lines}\t{raised}")
    ET.indent(root)
    if out.exists() or out.is_symlink():
        raise ValueError(f"output already exists: {out}")
    stage = Path(tempfile.mkdtemp(prefix=".braille-", dir=out.parent))
    try:
        ET.ElementTree(root).write(stage / "sheets.pef", encoding="utf-8", xml_declaration=True)
        (stage / "proof.txt").write_bytes(("\n".join(rows) + "\n").encode())
        (stage / "layout.tsv").write_bytes(("\n".join(layout) + "\n").encode())
        stage.rename(out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return f"{headers['title']} | {across} × {down} = {across * down} sheets | {sum(map(sum, canvas))} raised dots"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("out", type=Path, help="new output directory (parent must exist)")
    args = parser.parse_args()
    try:
        print(export(args.recipe, args.out))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"plot: {exc}\n")


if __name__ == "__main__":
    main()
