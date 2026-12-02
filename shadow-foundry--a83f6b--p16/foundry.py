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


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def build(source, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"output already exists: {destination}. Choose a new directory.")
    if not destination.parent.is_dir():
        raise ValueError("the output parent directory must exist")
    with source.open("rb") as fp:
        raw = fp.read(65537)
    if len(raw) > 65536:
        raise ValueError("drawing exceeds 64 KiB")
    drawing = json.loads(raw.decode("utf-8"))
    hull = carve(drawing)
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
        (bundle / "input.json").write_text(dump({k: drawing[k] for k in ("name", *VIEWS) if k in drawing}), encoding="utf-8")
        (bundle / "report.json").write_text(dump(data), encoding="utf-8")
        (bundle / "proof.svg").write_text(plate(title, hull.size, obj, checked, drawing, hull.missing), encoding="utf-8")
        os.rename(bundle, destination)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path, help="JSON with front, right and top #/. masks")
    parser.add_argument("output", type=Path, help="new directory for OBJ, SVG and JSON")
    args = parser.parse_args()
    try:
        result = build(args.drawing, args.output)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"foundry: {error}\n")
    print(f'{result["status"]} · {result["mesh"]["enclosed_voxels"]} voxels · {len(result["unsupported"])} unsupported · {args.output}')
    for item in result["unsupported"][:8]:
        sets = ", ".join(f"{k} permits {v}" for k, v in item["permitted"].items())
        print(f'  {item["view"]} row {item["row"]}, column {item["column"]}: {item["axis"]}: {sets}')
    if len(result["unsupported"]) > 8:
        print("  See report.json for the complete list.")
    return 3 if result["unsupported"] else 0


if __name__ == "__main__":
    sys.exit(main())
