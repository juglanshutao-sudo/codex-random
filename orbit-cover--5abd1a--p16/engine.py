"""Square-grid exact cover with indistinguishable copies and deterministic search."""
from collections import defaultdict
from dataclasses import dataclass
from time import monotonic


def points(rows, field):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24 or not isinstance(rows[0], str):
        raise ValueError(f"{field} requires 1–24 rows of # and .")
    width = len(rows[0])
    if not 1 <= width <= 24 or any(not isinstance(r, str) or len(r) != width or set(r) - set("#.") for r in rows):
        raise ValueError(f"{field} requires a rectangular mask at most 24 cells wide")
    cells = {(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "#"}
    if not cells:
        raise ValueError(f"{field} contains no occupied cell")
    return cells


def norm(cells):
    x0 = min(x for x, _ in cells)
    y0 = min(y for _, y in cells)
    return tuple(sorted((x - x0, y - y0) for x, y in cells))


def orientations(shape, reflect):
    variants = set()
    for sign in ((1, -1) if reflect else (1,)):
        spin = [(sign * x, y) for x, y in shape]
        for _ in range(4):
            variants.add(norm(spin))
            spin = [(-y, x) for x, y in spin]
    return tuple(sorted(variants))


def connected(shape):
    seed = next(iter(shape))
    stack, visited = [seed], {seed}
    while stack:
        x, y = stack.pop()
        for p in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
            if p in shape and p not in visited:
                stack.append(p)
                visited.add(p)
    return visited == shape


@dataclass
class Kind:
    aliases: list
    forms: tuple
    count: int

@dataclass
class Puzzle:
    title: str
    board: set
    width: int
    height: int
    kinds: list
    reflect: bool


def label(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"{field} requires 1–{limit} printable characters")
    return value


def parse(data):
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("expected an OrbitCover version 1 object")
    required = {"title", "board", "pieces", "reflections", "version"}
    if set(data) != required:
        raise ValueError(f"expected source fields {', '.join(sorted(required))}")
    title = label(data["title"], "title", 40)
    board = points(data["board"], "board")
    reflect = data["reflections"]
    if type(reflect) is not bool or not isinstance(data["pieces"], list) or not 1 <= len(data["pieces"]) <= 64:
        raise ValueError("expected boolean reflections and 1–64 inventory entries")
    groups = {}
    names = set()
    for entry in data["pieces"]:
        if not isinstance(entry, dict) or set(entry) != {"name", "shape", "count"}:
            raise ValueError("each piece requires name, shape and count")
        name = label(entry["name"], "piece name", 32)
        count = entry["count"]
        if name in names or type(count) is not int or not 1 <= count <= 576:
            raise ValueError("piece names must be distinct and counts must be integers from 1 to 576")
        names.add(name)
        shape = points(entry["shape"], name)
        if not connected(shape) or len(shape) < 2:
            raise ValueError(f"{name} must have at least two edge-connected cells")
        forms = orientations(shape, reflect)
        group = groups.setdefault(forms, Kind([], forms, 0))
        group.aliases.append(name)
        group.count += count
    if len(groups) > 12:
        raise ValueError("a print sheet supports up to 12 distinct tile shapes")
    return Puzzle(title, board, len(data["board"][0]), len(data["board"]), list(groups.values()), reflect)


def tile_id(i):
    return chr(65 + i)


def solve(puzzle, emit, *, max_nodes=None, max_solutions=None, timeout=None):
    start = monotonic()
    cells = sorted(puzzle.board, key=lambda p: (p[1], p[0]))
    index = {p:i for i,p in enumerate(cells)}
    by_cell = defaultdict(list)
    rows = []
    found = nodes = 0
    stopped = None
    selected = []
    remain = [kind.count for kind in puzzle.kinds]

    def time_up():
        return timeout is not None and monotonic() - start >= timeout

    def visit(free):
        nonlocal stopped, found, nodes
        if time_up():
            stopped = "timeout"
        elif max_nodes is not None and nodes >= max_nodes:
            stopped = "node_limit"
        if stopped:
            return
        nodes += 1
        if free == 0:
            found += 1
            emit([{"tile": tile_id(i), "cells": list(coords)} for i, _, coords in selected])
            if max_solutions is not None and found >= max_solutions:
                stopped = "solution_limit"
            return
        target = free
        best = None
        while target:
            bit = target & -target
            options = [r for r in by_cell[bit.bit_length()-1] if remain[r[0]] and r[1] & free == r[1]]
            if not options:
                return
            if best is None or len(options) < len(best):
                best = options
            target ^= bit
        for row in best:
            i, mask, _ = row
            selected.append(row)
            remain[i] -= 1
            visit(free ^ mask)
            remain[i] += 1
            selected.pop()
            if stopped:
                return

    area = sum(len(k.forms[0]) * k.count for k in puzzle.kinds)
    if area == len(cells):
        for i, kind in enumerate(puzzle.kinds):
            for form in kind.forms:
                anchor_x, anchor_y = form[0]
                for x, y in cells:
                    if time_up():
                        stopped = "timeout"
                        break
                    coords = tuple((x+dx-anchor_x,y+dy-anchor_y) for dx,dy in form)
                    if all(p in index for p in coords):
                        mask = sum(1 << index[p] for p in coords)
                        row = i, mask, coords
                        rows.append(row)
                        for p in coords:
                            by_cell[index[p]].append(row)
                if stopped:
                    break
            if stopped:
                break
        if not stopped:
            visit((1 << len(cells)) - 1)
    verdict = "multiple" if found >= 2 else "inconclusive" if stopped else "unique" if found else "impossible"
    return {"solution_count": found, "exhaustive": stopped is None, "verdict": verdict,
            "stop_reason": stopped or ("area_mismatch" if area != len(cells) else "search_exhausted"),
            "nodes": nodes, "placements": len(rows), "board_cells": len(cells), "inventory_area": area,
            "equivalence": "fixed board coordinates; identical tile copies interchangeable",
            "inventory": [{"tile": tile_id(i), "aliases": k.aliases, "count": k.count,
                           "orientations":len(k.forms)} for i,k in enumerate(puzzle.kinds)]}
