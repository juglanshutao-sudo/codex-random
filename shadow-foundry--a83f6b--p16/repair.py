"""Add just enough ink to admit a chosen voxel along an unsupported silhouette ray."""
from hull import VIEWS


def choices(drawing, hull, view, row, column):
    if view not in VIEWS:
        raise ValueError("view must be front, right or top")
    if not (0 <= row < len(drawing[view]) and 0 <= column < len(drawing[view][row])):
        raise ValueError("selected pixel is outside the drawing")
    if drawing[view][row][column] != "#" or hull.projected[view][row][column] == "#":
        raise ValueError("select an unsupported black pixel, marked by a red cross on the proof")
    width, depth, height = hull.size
    options = []
    axis = {"front": "y", "right": "x", "top": "z"}[view]
    for distance in range(dict(x=width, y=depth, z=height)[axis]):
        if view == "front":
            x, y, z = column, distance, height - 1 - row
        elif view == "right":
            x, y, z = distance, column, height - 1 - row
        else:
            x, y, z = column, depth - 1 - row, distance
        coordinates = (("front", height-1-z, x), ("right", height-1-z, y), ("top", depth-1-y, x))
        edits = [dict(view=v, row=r, column=c) for v,r,c in coordinates if drawing[v][r][c] == "."]
        options.append(dict(axis=axis, depth=distance, cell_xyz=[x,y,z], added_ink=edits))
    return sorted(options, key=lambda item: (len(item["added_ink"]), item["depth"]))


def support(drawing, hull, view, row, column, distance):
    options = choices(drawing, hull, view, row, column)
    if not 0 <= distance < len(options):
        raise ValueError(f"depth must be in 0..{len(options)-1} along {options[0]['axis']}")
    record = next(item for item in options if item["depth"] == distance)
    updated = {**drawing, **{v: list(drawing[v]) for v in VIEWS}}
    for edit in record["added_ink"]:
        v, r, c = edit["view"], edit["row"], edit["column"]
        line = updated[v][r]
        updated[v][r] = line[:c] + "#" + line[c+1:]
    record["requested"] = dict(view=view, row=row, column=column)
    return updated, record
