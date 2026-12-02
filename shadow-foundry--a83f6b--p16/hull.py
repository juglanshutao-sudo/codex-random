"""Exact carving on three mutually perpendicular, unit-spaced grids."""

from dataclasses import dataclass

VIEWS = ("front", "right", "top")
MAX_AXIS = 48
Cell = tuple[int, int, int]


@dataclass
class Hull:
    size: Cell
    cells: set[Cell]
    projected: dict[str, list[str]]
    missing: list[dict]


def dimensions(drawing):
    if not isinstance(drawing, dict):
        raise ValueError("the drawing must be a JSON object")
    if "name" in drawing and (not isinstance(drawing["name"], str) or len(drawing["name"]) > 100
                              or any(not ch.isprintable() for ch in drawing["name"])):
        raise ValueError("name must contain at most 100 printable characters")
    for view in VIEWS:
        rows = drawing.get(view)
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_AXIS:
            raise ValueError(f"{view} must have 1–{MAX_AXIS} rows")
        if not all(isinstance(row, str) and 1 <= len(row) <= MAX_AXIS for row in rows):
            raise ValueError(f"{view} rows must be strings of 1–{MAX_AXIS} pixels")
        for index, row in enumerate(rows):
            if len(row) != len(rows[0]) or set(row) - set("#."):
                raise ValueError(f"{view} row {index} is ragged or contains a symbol other than # or .")
    width, height = len(drawing["front"][0]), len(drawing["front"])
    depth = len(drawing["right"][0])
    if (len(drawing["right"]), len(drawing["top"]), len(drawing["top"][0])) != (height, depth, width):
        raise ValueError("front/right heights, right width/top height and front/top widths must agree")
    return width, depth, height


def carve(drawing):
    width, depth, height = dimensions(drawing)
    front, right, top = (drawing[key] for key in VIEWS)
    cells = set()
    images = {view: [list("." * len(row)) for row in drawing[view]] for view in VIEWS}
    for z in range(height):
        row = height - 1 - z
        for y in range(depth):
            if right[row][y] == ".":
                continue
            plan_row = depth - 1 - y
            for x in range(width):
                if front[row][x] == "#" and top[plan_row][x] == "#":
                    cells.add((x, y, z))
                    images["front"][row][x] = images["right"][row][y] = images["top"][plan_row][x] = "#"

    missing = []
    for view in VIEWS:
        for row, line in enumerate(drawing[view]):
            for column, mark in enumerate(line):
                if mark != "#" or images[view][row][column] == "#":
                    continue
                if view == "front":
                    axis = "y"
                    permitted = {"right": [y for y in range(depth) if right[row][y] == "#"],
                                 "top": [y for y in range(depth) if top[depth-1-y][column] == "#"]}
                elif view == "right":
                    axis = "x"
                    permitted = {"front": [x for x in range(width) if front[row][x] == "#"],
                                 "top": [x for x in range(width) if top[depth-1-column][x] == "#"]}
                else:
                    axis = "z"
                    permitted = {"front": [z for z in range(height) if front[height-1-z][column] == "#"],
                                 "right": [z for z in range(height) if right[height-1-z][depth-1-row] == "#"]}
                missing.append(dict(view=view, row=row, column=column, axis=axis, permitted=permitted))
    projected = {view: ["".join(row) for row in images[view]] for view in VIEWS}
    return Hull((width, depth, height), cells, projected, missing)


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    for source in map(Path, sys.argv[1:]):
        hull = carve(json.loads(source.read_text()))
        print(source, hull.size, len(hull.cells), "voxels", hull.missing)
