"""Carve a sculpture and publish a model, three verified shadows and a proof sheet."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from hull import VIEWS, carve
from inspect_obj import inspect
from mesh import surface_obj
from plate import plate
from repair import choices, support


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def read_drawing(source):
    with source.open("rb") as fp:
        raw = fp.read(65537)
    if len(raw) > 65536:
        raise ValueError("drawing exceeds 64 KiB")
    return json.loads(raw.decode("utf-8"))


def build(source, destination, requested=None):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"output already exists: {destination}. Choose a new directory.")
    if not destination.parent.is_dir():
        raise ValueError("the output parent directory must exist")
    original = read_drawing(source)
    drawing, hull = original, carve(original)
    revision = None
    if requested:
        drawing, revision = support(original, hull, *requested)
        previous = hull
        hull = carve(drawing)
        if tuple(revision["cell_xyz"]) not in hull.cells or not previous.cells <= hull.cells:
            raise ValueError("repaired hull failed support verification")
        revision.update(added_voxels=len(hull.cells)-len(previous.cells),
                        unsupported_before=len(previous.missing), unsupported_after=len(hull.missing))
    title = drawing.get("name") or "Untitled sculpture"
    status = "incompatible" if hull.missing else "exact"
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        bundle = Path(work) / "bundle"
        bundle.mkdir()
        mesh_path = bundle / "hull.obj"
        mesh_path.write_text(surface_obj(hull.cells), encoding="utf-8")
        obj = mesh_path.read_text(encoding="utf-8")
        checked = inspect(obj, hull.size)
        if checked["projections"] != hull.projected or checked["enclosed_voxels"] != len(hull.cells):
            raise ValueError("OBJ read-back disagrees with carving")
        data = dict(name=title, status=status, size_xyz=hull.size,
                    row_column_origin="zero-based, top-left", mesh=checked, unsupported=hull.missing)
        if revision:
            data["revision"] = revision
            (bundle / "original.json").write_text(dump(original), encoding="utf-8")
        (bundle / "input.json").write_text(dump({k: drawing[k] for k in ("name", *VIEWS) if k in drawing}), encoding="utf-8")
        (bundle / "report.json").write_text(dump(data), encoding="utf-8")
        (bundle / "proof.svg").write_text(plate(title, hull.size, obj, checked, drawing, hull.missing, revision), encoding="utf-8")
        os.rename(bundle, destination)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path, help="JSON with front, right and top #/. masks")
    parser.add_argument("output", nargs="?", type=Path, help="new directory for OBJ, SVG and JSON")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--choices", nargs=3, metavar=("VIEW","ROW","COL"),
                       help="list the ink additions for each possible depth of an unsupported pixel")
    modes.add_argument("--support", nargs=4, metavar=("VIEW","ROW","COL","DEPTH"),
                       help="preserve the selected mark by admitting a voxel at this depth")
    args = parser.parse_args()
    try:
        if args.choices:
            if args.output:
                parser.error("--choices lists options on stdout and takes no output directory")
            view, row, column = args.choices
            drawing = read_drawing(args.drawing)
            for option in choices(drawing, carve(drawing), view, int(row), int(column)):
                edits = ", ".join(f"{p['view']}[{p['row']},{p['column']}]" for p in option["added_ink"])
                print(f"{option['axis']}={option['depth']}  add {len(option['added_ink'])}: {edits}")
            return 0
        if not args.output:
            parser.error("provide a new output directory")
        requested = [args.support[0], *map(int, args.support[1:])] if args.support else None
        result = build(args.drawing, args.output, requested)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"foundry: {error}\n")
    print(f'{result["status"]} · {result["mesh"]["enclosed_voxels"]} voxels · {len(result["unsupported"])} unsupported · {args.output}')
    if "revision" in result:
        print(f'  Supported voxel {result["revision"]["cell_xyz"]}; added {result["revision"]["added_voxels"]} voxels to the hull.')
    for item in result["unsupported"][:8]:
        sets = ", ".join(f"{k} permits {v}" for k, v in item["permitted"].items())
        print(f'  {item["view"]} row {item["row"]}, column {item["column"]}: {item["axis"]}: {sets}')
    if len(result["unsupported"]) > 8:
        print("  See report.json for the complete list.")
    return 3 if result["unsupported"] else 0


if __name__ == "__main__":
    sys.exit(main())
