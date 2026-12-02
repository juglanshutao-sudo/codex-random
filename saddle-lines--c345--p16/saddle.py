"""Trace level lines on a rectilinear grid, retaining a witness for every cell."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import json
import math
from pathlib import Path
import sys


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, Fraction)):
        raise ValueError("expected finite numeric grid values, axes and levels")
    result = Fraction(value)
    if not math.isfinite(float(result)):
        raise ValueError("value outside the finite output range")
    return result


def axis(data, key, count):
    values = data.get(key, list(range(count)))
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"{key} axis length must equal {count}")
    values = [number(v) for v in values]
    if any(float(a) >= float(b) for a, b in zip(values, values[1:])):
        raise ValueError(f"{key} axis must increase at binary64 output precision")
    return values


@dataclass
class Grid:
    x: list
    y: list
    z: list

    @classmethod
    def read(cls, data):
        rows = data.get("z") if isinstance(data, dict) else None
        if not isinstance(rows, list) or len(rows) < 2 or not isinstance(rows[0], list):
            raise ValueError("z must contain at least two rows and columns")
        w = len(rows[0])
        if w < 2 or any(not isinstance(row, list) or len(row) != w for row in rows):
            raise ValueError("z must be rectangular with at least two columns")
        z = [[None if v is None else number(v) for v in row] for row in rows]
        return cls(axis(data, "x", w), axis(data, "y", len(z)), z)


def lerp(a, b, t):
    return a + (b - a) * t


def cell_segments(values, level):
    """Return side pairs and the exact critical point if four sides cross."""
    a, b, c, d = [v - level for v in values]
    high = [v > 0 for v in (a, b, c, d)]
    sides = [i for i in range(4) if high[i] != high[(i + 1) % 4]]
    if len(sides) < 4:
        return ([sides] if sides else []), None
    determinant = a*c - b*d
    k = a - b + c - d
    critical = ((a - d)/k, (a - b)/k)
    if determinant > 0:
        pairs = [(0, 1), (2, 3)]
    elif determinant < 0:
        pairs = [(0, 3), (1, 2)]
    else:
        pairs = [(0, 2), (1, 3)]
    return pairs, (determinant, critical, determinant/k)


def stitch(segments, positions, centers):
    adjacency = defaultdict(list)
    for sid, (a, b) in enumerate(segments):
        adjacency[a].append(sid)
        adjacency[b].append(sid)
    used = set()
    ends = [key for key in adjacency if len(adjacency[key]) == 1]
    paths = []
    collapsed = []
    for start in ends + list(adjacency):
        node = start
        coords = [positions[start]]
        trail = []
        while True:
            sid = next((item for item in adjacency[node] if item not in used), None)
            if sid is None:
                break
            used.add(sid)
            trail.append(sid)
            a, b = segments[sid]
            node = b if node == a else a
            points = [centers[sid], positions[node]] if sid in centers else [positions[node]]
            for point in points:
                if coords[-1] != point:
                    coords.append(point)
        if len(coords) > 1:
            paths.append((coords, trail, node == start))
        elif trail:
            collapsed.append(trail)
    return paths, collapsed


def trace(grid, levels):
    features = []
    traces = []
    for index, level in enumerate(map(number, levels)):
        positions, centers, segments, cells = {}, {}, [], []
        for r in range(len(grid.y) - 1):
            for col in range(len(grid.x) - 1):
                z = grid.z
                values = (z[r][col], z[r][col+1], z[r+1][col+1], z[r+1][col])
                cell = {"rc": [r, col], "segments": []}
                cells.append(cell)
                if None in values:
                    cell["case"] = "masked"
                    continue
                cell["case"] = sum(1 << i for i, v in enumerate(values) if v > level)
                pairs, saddle = cell_segments(values, level)
                if not pairs:
                    continue
                ids = (f"H:{r}:{col}", f"V:{r}:{col+1}", f"H:{r+1}:{col}", f"V:{r}:{col}")
                x0, x1 = grid.x[col:col+2]
                y0, y1 = grid.y[r:r+2]
                vertices = ((x0,y0), (x1,y0), (x1,y1), (x0,y1))
                if saddle is not None:
                    q, (u,v), critical_value = saddle
                    center = [float(lerp(x0,x1,u)), float(lerp(y0,y1,v))]
                    cell["saddle"] = {"Q": str(q), "xy": center,
                                      "value_minus_level": str(critical_value)}
                for pair in pairs:
                    sid = len(segments)
                    edge_keys = [ids[i] for i in pair]
                    for i, key in zip(pair, edge_keys):
                        if key in positions:
                            continue
                        j = (i+1) % 4
                        t = (level-values[i])/(values[j]-values[i])
                        positions[key] = [float(lerp(h,k,t)) for h,k in zip(vertices[i],vertices[j])]
                    segments.append(edge_keys)
                    cell["segments"].append({"id": sid, "sides": "".join("SENW"[i] for i in pair),
                                             "edges": edge_keys})
                    if saddle is not None and saddle[0] == 0:
                        centers[sid] = center
        paths, collapsed = stitch(segments, positions, centers)
        for j, (coords, trail, closed) in enumerate(paths):
            features.append({"type": "Feature", "id": f"L{index}-P{j}",
                             "properties": {"level": float(level), "level_exact": str(level),
                                            "closed": closed, "segments": trail},
                             "geometry": {"type": "LineString", "coordinates": coords}})
        traces.append({"level_exact": str(level), "cells": cells, "edge_xy": positions,
                       "collapsed_trails": collapsed})
    return {"type": "FeatureCollection", "features": features}, {"levels": traces}


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",",":"), allow_nan=False)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path, help="JSON with z (south row first), optional increasing x and y")
    parser.add_argument("--level", type=Decimal, action="append", required=True, help="repeat for multiple levels")
    parser.add_argument("--out", type=Path, required=True, help="directory for lines.geojson and cells.json")
    parser.add_argument("--map", action="store_true", help="also write a static field map to map.svg")
    args = parser.parse_args()
    try:
        grid = Grid.read(json.loads(args.grid.read_text(), parse_float=Decimal))
        lines, witnesses = trace(grid, args.level)
        args.out.mkdir(exist_ok=True, parents=True)
        dump(args.out/"lines.geojson", lines)
        dump(args.out/"cells.json", witnesses)
        if args.map:
            from fieldmap import render
            (args.out/"map.svg").write_text(render(grid, lines, witnesses))
        print(f"{len(lines['features'])} paths · {len(witnesses['levels'])} levels · {args.out}")
    except (OSError, ValueError, ArithmeticError) as error:
        parser.exit(2, f"input/output error: {error}\n")


if __name__ == "__main__":
    main()
