"""Build an OBJ bundle, inspect one stencil, or replay it on an edited cage."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from preview import render
from surface import Mesh, edge, evaluate, obj_text, read_obj, subdivide, topology

SCHEMA = "quad-stencil/1"


def serialize(cage, mesh, rows, args):
    return {
        "schema": SCHEMA, "index_base": 1, "levels": args.levels, "boundary": args.boundary,
        "control_count": len(cage.points),
        "control_faces": [[i+1 for i in f] for f in cage.faces],
        "output_faces": [[i+1 for i in f] for f in mesh.faces],
        "weights": [[[i+1, w] for i, w in row.items()] for row in rows],
    }


def load_stencil(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        if data["schema"] != SCHEMA or data["index_base"] != 1:
            raise ValueError("unknown stencil format")
        count = data["control_count"]
        if type(count) is not int or count < 3:
            raise ValueError("invalid control vertex count")
        rows = []
        for row in data["weights"]:
            decoded = {}
            for i, w in row:
                if (type(i) is not int or not 1 <= i <= count or i-1 in decoded or
                    type(w) not in (int, float) or not math.isfinite(w) or w < 0):
                    raise ValueError("invalid stencil entry")
                decoded[i-1] = w
            if abs(math.fsum(decoded.values())-1) > 1e-10:
                raise ValueError("stencil weights must sum to one")
            rows.append(decoded)
        for key, size in (("control_faces", count), ("output_faces", len(rows))):
            if any(type(i) is not int for f in data[key] for i in f):
                raise ValueError("invalid face index")
            faces = [tuple(i-1 for i in f) for f in data[key]]
            if key == "output_faces" and any(len(f) != 4 for f in faces):
                raise ValueError("expected quadrilateral output faces")
            topology(size, faces)
            data[key] = faces
    except (TypeError, KeyError, IndexError) as err:
        raise ValueError("malformed stencil data") from err
    return data, rows


def crease_selection(paths):
    """Translate ordered one-based control paths into distinct undirected edges."""
    selected = set()
    for path in paths:
        try:
            ids = [int(i) - 1 for i in path.split(",")]
        except ValueError as err:
            raise ValueError(f"crease path must use comma-separated vertex IDs: {path}") from err
        if len(ids) < 2 or min(ids) < 0:
            raise ValueError("crease path needs at least two positive control vertex IDs")
        for a, b in zip(ids, ids[1:]):
            pair = edge(a,b)
            if a == b or pair in selected:
                raise ValueError(f"repeated or zero-length crease edge {a+1}--{b+1}")
            selected.add(pair)
    return selected


def build(args):
    if args.out.exists():
        raise ValueError(f"output already exists: {args.out}")
    cage = read_obj(args.obj)
    creases = crease_selection(args.crease)
    if args.sharp_levels and not creases:
        raise ValueError("--sharp-levels requires a --crease path")
    sharp_levels = (args.sharp_levels or 1) if creases else 0
    mesh, rows = subdivide(cage, args.levels, args.boundary, creases, sharp_levels)
    data = serialize(cage, mesh, rows, args)
    if creases:
        data["crease_edges"] = [[a+1,b+1] for a,b in sorted(creases)]
        data["sharp_levels"] = sharp_levels
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir()
        (bundle / "mesh.obj").write_text(obj_text(mesh), encoding="utf-8")
        (bundle / "stencils.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
        (bundle / "preview.svg").write_text(render(cage, mesh, args.levels, args.boundary, args.obj.name, creases, sharp_levels), encoding="utf-8")
        bundle.rename(args.out)
    print(f"{args.out}: {len(mesh.points)} vertices, {len(mesh.faces)} quads")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("build", help="refine an OBJ into a new directory")
    create.add_argument("obj", type=Path)
    create.add_argument("--levels", type=int, choices=range(1, 7), default=2)
    create.add_argument("--boundary", choices=["smooth", "corners"], default="smooth")
    create.add_argument("--crease", action="append", default=[], metavar="I,J,...",
                        help="tag interior edges along a path of one-based control IDs; repeat for more paths")
    create.add_argument("--sharp-levels", type=int, choices=range(1, 7),
                        help="apply the crease mask for this many refinements, then smooth (default 1)")
    create.add_argument("--out", type=Path, required=True)
    query = sub.add_parser("query", help="show control IDs and weights for an OBJ output vertex")
    query.add_argument("stencil", type=Path)
    query.add_argument("vertex", type=int)
    replay = sub.add_parser("replay", help="evaluate a saved stencil on a same-topology OBJ")
    replay.add_argument("stencil", type=Path)
    replay.add_argument("cage", type=Path)
    replay.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "build":
            build(args)
            return
        data, rows = load_stencil(args.stencil)
        if args.command == "query":
            if not 1 <= args.vertex <= len(rows):
                raise ValueError(f"vertex ID must be in 1..{len(rows)}")
            print(json.dumps({"vertex": args.vertex, "weights": data["weights"][args.vertex-1]}))
            return
        cage = read_obj(args.cage)
        if len(cage.points) != data["control_count"] or cage.faces != data["control_faces"]:
            raise ValueError("control vertex IDs, polygon order and winding must match the saved cage")
        output = Mesh(evaluate(cage.points, rows), data["output_faces"])
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.out.parent) as temp:
            temp.write(obj_text(output))
            temp.flush()
            # Publish only after the whole file exists, and never replace a previous export.
            os.link(temp.name, args.out)
        print(f"{args.out}: {len(output.points)} vertices, {len(output.faces)} quads")
    except (OSError, ValueError, OverflowError) as err:
        parser.exit(2, f"quad-stencil: {err}\n")


if __name__ == "__main__":
    main()
