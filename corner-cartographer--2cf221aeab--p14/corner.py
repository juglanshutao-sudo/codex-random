"""Polygonize binary tile masks with exact integer coordinates."""
from __future__ import annotations
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

# CCW square, interior to the left. Coordinates are (east, north).
SQUARE = ((0, 0), (1, 0), (1, 1), (0, 1))
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))
Point = tuple[int, int]
Ring = tuple[Point, ...]


class Result(NamedTuple):
    polygons: tuple[tuple[Ring, ...], ...]
    area: int
    perimeter: int

    def geometry(self):
        return {"type": "MultiPolygon", "coordinates": self.polygons}

    def stats(self):
        return {"area": self.area, "perimeter": self.perimeter,
                "components": len(self.polygons),
                "holes": sum(len(p) - 1 for p in self.polygons)}


def parse_mask(text: str) -> set[Point]:
    lines = text.splitlines()
    if not lines or not lines[0]:
        raise ValueError("empty raster; supply at least one row and column")
    cells = set()
    for y, line in enumerate(reversed(lines)):
        if len(line) != len(lines[0]):
            raise ValueError(f"row {len(lines)-y} has inconsistent width")
        if set(line) - {".", "#"}:
            raise ValueError(f"row {len(lines)-y} contains a character other than . or #")
        cells.update((x, y) for x, c in enumerate(line) if c == "#")
    return cells


def twice_area(ring):
    return sum(x * b - y * a for (x, y), (a, b) in zip(ring, ring[1:]))


def canonical(points):
    corners = []
    for i, p in enumerate(points):
        prev, nxt = points[i - 1], points[(i + 1) % len(points)]
        if prev[0] == p[0] == nxt[0] or prev[1] == p[1] == nxt[1]:
            continue
        corners.append(p)
    start = corners.index(min(corners))
    return tuple(corners[start:] + corners[:start + 1])


def trace(cells):
    outgoing = defaultdict(dict)
    for x, y in cells:
        for d, (dx, dy) in enumerate(SQUARE):
            # A boundary has an empty neighbour on the right.
            rx, ry = DIRS[(d - 1) % 4]
            if (x + rx, y + ry) not in cells:
                a = (x + dx, y + dy)
                vx, vy = DIRS[d]
                outgoing[a][d] = (a[0] + vx, a[1] + vy)
    remaining = {(a, d) for a, destinations in outgoing.items() for d in destinations}
    rings = []
    perimeter = len(remaining)
    while remaining:
        edge = next(iter(remaining))
        origin = edge
        # A walk can visit the same vertex twice at a pinched hole.
        # Extract that subcycle immediately to yield only simple rings.
        path = [edge[0]]
        position = {edge[0]: 0}
        while True:
            a, d = edge
            remaining.remove(edge)
            b = outgoing[a][d]
            if b in position:
                i = position[b]
                rings.append(canonical(path[i:]))
                for v in path[i + 1:]:
                    del position[v]
                del path[i + 1:]
            else:
                position[b] = len(path)
                path.append(b)
            # Left before straight before right keeps diagonal solids separate.
            nd = next(t for t in ((d+1)%4, d, (d-1)%4) if t in outgoing[b])
            edge = (b, nd)
            if edge == origin:
                break
    return rings, perimeter


def polygonize(cells):
    """Accept an iterable of occupied integer (x,y) pairs in any order."""
    pending = set()
    for point in cells:
        x, y = point
        if type(x) is not int or type(y) is not int:
            raise ValueError("expected integer tile coordinates")
        pending.add((x, y))
    area = len(pending)
    perimeter = 0
    polys = []
    while pending:
        seed = pending.pop()
        component = {seed}
        stack = [seed]
        while stack:
            x, y = stack.pop()
            for dx, dy in DIRS:
                q = (x + dx, y + dy)
                if q in pending:
                    pending.remove(q)
                    component.add(q)
                    stack.append(q)
        rings, length = trace(component)
        perimeter += length
        shells = [r for r in rings if twice_area(r) > 0]
        holes = sorted(r for r in rings if twice_area(r) < 0)
        if len(shells) != 1 or sum(twice_area(r) for r in rings) != 2*len(component):
            raise ArithmeticError("boundary traversal violated area or component topology")
        polys.append((shells[0], *holes))
    return Result(tuple(sorted(polys)), area, perimeter)


def wkt(result):
    if not result.polygons:
        return "MULTIPOLYGON EMPTY"
    def ring_text(r):
        return "(" + ", ".join(f"{x} {y}" for x,y in r) + ")"
    body = ", ".join("(" + ", ".join(map(ring_text, p)) + ")" for p in result.polygons)
    return "MULTIPOLYGON (" + body + ")"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mask", help="rectangular ./# file, or - for standard input")
    parser.add_argument("--format", choices=["geojson", "wkt", "stats"], default="geojson")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.mask == "-" else Path(args.mask).read_text(encoding="utf8")
        result = polygonize(parse_mask(text))
        if args.format == "wkt":
            print(wkt(result))
        else:
            print(json.dumps(result.stats() if args.format == "stats" else result.geometry(),
                             separators=(",", ":")))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"corner: {exc}\n")


if __name__ == "__main__":
    main()
