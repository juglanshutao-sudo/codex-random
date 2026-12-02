#!/usr/bin/env python3
"""Proof-cut a faceting schedule and reopen its evidence."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from drawing import measurement, schedule, sheet
from model import build


def unique(items):
    out = dict(items)
    if len(out) != len(items):
        raise ValueError("repeated JSON object key")
    return out


def read(path):
    if path.stat().st_size > 512_000:
        raise ValueError("design exceeds 512 kB")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def encode(data, pretty=False):
    return json.dumps(data, indent=2 if pretty else None, ensure_ascii=False,
                      allow_nan=False, separators=None if pretty else (",",":"))+"\n"


def exports(design, r):
    svg = sheet(r)
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["step","x_mm","y_mm","z_mm","supporting_faces"])
    for step in r["steps"]:
        for p in step["meetpoints"]:
            writer.writerow([step["step"],*p["xyz_mm"]," ".join(p["faces"])])
    return {"design.json":encode(design,True), "ledger.json":encode(r),
            "sheet.svg":svg+"\n","print.html":schedule(r,svg)+"\n","meets.csv":output.getvalue()}


def proof(source, dest):
    if os.path.lexists(dest):
        raise ValueError(f"output already exists: {dest}")
    design = read(source)
    r = build(design)
    bundle = exports(design, r)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/"proof"
        stage.mkdir()
        for file, data in bundle.items():
            (stage/file).write_bytes(data.encode())
        stage.rename(dest)
    return r


def verify(dest):
    design = read(dest/"design.json")
    r = build(design)
    # Original bundles predate meetpoint settings and use the first print layout.
    with (dest/"ledger.json").open("rb") as stream:
        v1 = stream.read(32).startswith(b'{"format":"facet-ledger/1",')
    if v1 and all(step["setting"] != "through_faces" for step in r["steps"]):
        r["format"] = "facet-ledger/1"
    for file, data in exports(design, r).items():
        if (dest/file).read_bytes() != data.encode():
            raise ValueError(f"replay differs at {file}")
    return r


def compare(left, right):
    a, b = build(read(left)), build(read(right))
    if a["gear"] != b["gear"] or a["blank_mm"] != b["blank_mm"]:
        raise ValueError("comparison requires the same gear and blank")
    first = None
    for s,t in zip(a["steps"],b["steps"]):
        if s["normal"] != t["normal"] or s["offset_mm"] != t["offset_mm"]:
            first = s["step"]
            break
    if first is None and len(a["steps"]) != len(b["steps"]):
        first = min(len(a["steps"]),len(b["steps"]))+1
    return dict(first_changed_plane_step=first, left_volume_mm3=a["final_volume_mm3"],
                right_volume_mm3=b["final_volume_mm3"],
                right_minus_left_mm3=b["final_volume_mm3"]-a["final_volume_mm3"],
                step_labels_only_on_left=sorted(set(a["facets"])-set(b["facets"])),
                step_labels_only_on_right=sorted(set(b["facets"])-set(a["facets"])))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    cmd = sub.add_parser("proof",help="replay a JSON design into a new proof directory")
    cmd.add_argument("design",type=Path)
    cmd.add_argument("destination",type=Path)
    cmd = sub.add_parser("verify",help="reopen a saved proof and replay all five artifacts")
    cmd.add_argument("destination",type=Path)
    cmd = sub.add_parser("compare",help="compare plane histories and final facet survival")
    cmd.add_argument("left",type=Path)
    cmd.add_argument("right",type=Path)
    args = p.parse_args()
    try:
        if args.action == "compare":
            print(encode(compare(args.left,args.right),True),end="")
            return
        if args.action == "proof":
            r = proof(args.design,args.destination)
        else:
            r = verify(args.destination)
        print(f'{args.action}: {r["title"]} | {len(r["steps"])} cuts | '
              f'{len(r["facets"])} surviving faces | {measurement(r["final_volume_mm3"],6)} mm³ | {args.destination}')
    except (ValueError,OSError,OverflowError,RecursionError) as exc:
        p.exit(2,f"facet: {exc}\n")


if __name__ == "__main__":
    main()
