"""Polygonize binary tile masks with exact integer coordinates."""
from __future__ import annotations
import argparse
import json
import re
from contextlib import nullcontext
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
    return walk(outgoing), sum(len(options) for options in outgoing.values())


def walk(outgoing):
    remaining = {(a, d) for a, destinations in outgoing.items() for d in destinations}
    rings = []
    for edge in tuple(remaining):
        if edge not in remaining:
            continue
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
    return rings


def group_rings(rings, area):
    shells = [r for r in rings if twice_area(r) > 0]
    holes = sorted(r for r in rings if twice_area(r) < 0)
    if len(shells) != 1 or sum(twice_area(r) for r in rings) != 2 * area:
        raise ArithmeticError("boundary traversal violated area or component topology")
    return (shells[0], *holes)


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
        polys.append(group_rings(rings, len(component)))
    return Result(tuple(sorted(polys)), area, perimeter)


class RunComponents:
    """Union-by-size forest. Each horizontal run contributes its tile area."""
    def __init__(self):
        self.parents = []
        self.areas = []

    def add(self, area):
        i = len(self.parents)
        self.parents.append(i)
        self.areas.append(area)
        return i

    def root(self, i):
        while i != self.parents[i]:
            self.parents[i] = self.parents[self.parents[i]]
            i = self.parents[i]
        return i

    def join(self, i, j):
        a, b = self.root(i), self.root(j)
        if a != b:
            if self.areas[a] < self.areas[b]:
                a, b = b, a
            self.parents[b] = a
            self.areas[a] += self.areas[b]


def interfaces(row, neighbor):
    """Yield uncovered pieces of each run, visiting sorted spans in order."""
    cursor = 0
    for lo, hi, label in row:
        while cursor < len(neighbor) and neighbor[cursor][1] <= lo:
            cursor += 1
        j = cursor
        while j < len(neighbor) and neighbor[j][0] < hi:
            a, b, _ = neighbor[j]
            if lo < a:
                yield lo, a, label
            lo = max(lo, b)
            j += 1
        if lo < hi:
            yield lo, hi, label


def polygonize_rows(lines):
    """Polygonize a top-down stream of ./# lines without allocating individual tiles."""
    components = RunComponents()
    edges = []
    previous = []
    width = None
    height = 0
    def seam(above, below, y):
        for a, b, label in interfaces(above, below):
            edges.append((label, (a, y), 0, (b, y)))
        for a, b, label in interfaces(below, above):
            edges.append((label, (b, y), 2, (a, y)))

    for number, raw in enumerate(lines, 1):
        line = raw.removesuffix("\n").removesuffix("\r")
        if width is None:
            width = len(line)
        if not width:
            raise ValueError("empty raster; supply at least one row and column")
        if len(line) != width:
            raise ValueError(f"row {number} has inconsistent width")
        if re.search(r"[^.#]", line):
            raise ValueError(f"row {number} contains a character other than . or #")
        current = []
        y = -height
        j = 0
        for match in re.finditer(r"#+", line):
            a, b = match.span()
            label = components.add(b - a)
            current.append((a, b, label))
            edges.append((label, (a, y), 3, (a, y-1)))
            edges.append((label, (b, y-1), 1, (b, y)))
            while j < len(previous) and previous[j][1] <= a:
                j += 1
            k = j
            while k < len(previous) and previous[k][0] < b:
                components.join(previous[k][2], label)
                k += 1
        seam(previous, current, y)
        previous = current
        height += 1
    if not height:
        raise ValueError("empty raster; supply at least one row and column")
    seam(previous, [], -height)
    graphs = defaultdict(lambda: defaultdict(dict))
    perimeter = 0
    for label, (x, y), d, (u, v) in edges:
        outgoing = graphs[components.root(label)]
        outgoing[(x, y + height)][d] = (u, v + height)
        perimeter += abs(u - x) + abs(v - y)
    polys = [group_rings(walk(graph), components.areas[root]) for root, graph in graphs.items()]
    return Result(tuple(sorted(polys)), sum(components.areas[r] for r in graphs), perimeter)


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
        source = nullcontext(sys.stdin) if args.mask == "-" else Path(args.mask).open(encoding="utf8")
        with source as lines:
            result = polygonize_rows(lines)
        if args.format == "wkt":
            print(wkt(result))
        else:
            print(json.dumps(result.stats() if args.format == "stats" else result.geometry(),
                             separators=(",", ":")))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"corner: {exc}\n")


if __name__ == "__main__":
    main()
