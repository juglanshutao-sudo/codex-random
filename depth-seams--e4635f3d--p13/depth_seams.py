#!/usr/bin/env python3
"""Compose, inspect and exchange finite-volume deep samples."""
import argparse
from contextlib import contextmanager
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

import deep


@contextmanager
def new_directory(path):
    """Publish a complete output bundle; a failed operation can be retried."""
    out = Path(path)
    if out.exists():
        raise ValueError(f"output already exists: {out}; choose a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".depth-seams-", dir=out.parent))
    try:
        yield tmp
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def shift(ray, moves):
    if not moves:
        return ray
    result = []
    for s in ray:
        if s["kind"] == "surface":
            group = [(moves.get(s["id"], 0), s)]
        else:
            groups = {}
            for m in s["media"]:
                groups.setdefault(moves.get(m["id"], 0), []).append(m)
            group = [(delta, dict(s, media=parts)) for delta, parts in groups.items()]
        for delta, item in group:
            changed = dict(item, z=item["z"]+delta)
            if "back" in item:
                changed["back"] = item["back"]+delta
                if changed["back"] <= changed["z"]:
                    raise ValueError("shift loses volume thickness at float64 precision")
            if not all(math.isfinite(changed[k]) for k in ("z", "back") if k in changed):
                raise ValueError("shift overflows depth range")
            result.append(changed)
    return result


def compose(inputs, holdouts, moves):
    images = [deep.read(path) for path in inputs]
    cutters = [deep.read(path) for path in holdouts]
    w, h = images[0][:2]
    if any(im[:2] != (w, h) for im in images+cutters):
        raise ValueError("input dimensions differ; all images must share a pixel grid")
    seen = set()
    result, depths = [], []
    for p in range(w*h):
        samples = [s for _, _, image in images for s in image[p]]
        mask = [s for _, _, image in cutters for s in image[p]]
        try:
            if moves:
                for s in samples + mask:
                    seen.update([s["id"]] if s["kind"] == "surface" else [m["id"] for m in s["media"]])
            if any(s["kind"] != "surface" or s["rgba"][3] != 1 for s in mask):
                raise ValueError("holdout requires fully opaque surfaces or empty pixels")
            cutoff = min((s["z"] for s in shift(mask, moves)), default=None)
            result.append(deep.split(shift(samples, moves), cutoff))
            depths.append(cutoff)
        except (ArithmeticError, ValueError) as e:
            raise ValueError(f"pixel ({p%w},{p//w}): {e}") from e
    missing = sorted(moves.keys() - seen)
    if missing:
        raise ValueError(f"no sample with id {', '.join(missing)}")
    return w, h, result, depths


def display(linear):
    alpha = linear[:, :, 3:4]
    straight = np.divide(linear[:, :, :3], alpha, out=np.zeros_like(linear[:, :, :3]), where=alpha>0)
    rgb = np.clip(straight, 0, 1)
    srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb**(1/2.4) - .055)
    return Image.fromarray(np.rint(255*np.concatenate([srgb, alpha], axis=2)).astype("uint8"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf8")


def explain(w, h, pixels, xy, depths=None):
    x, y = xy
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError(f"pixel ({x},{y}) outside {w} × {h}")
    p = y*w+x
    rgba, rows = deep.evaluate(pixels[p], True)
    data = dict(pixel=[x,y], linear_premultiplied_rgba=rgba, steps=rows)
    if depths is not None:
        data["holdout_depth"] = depths[p]
    return data


def run_compose(args):
    moves = {}
    for sid, number in args.move:
        if sid in moves:
            raise ValueError(f"duplicate move for {sid}")
        moves[sid] = deep.finite(float(number), "shift")
    w, h, pixels, depths = compose(args.inputs, args.holdout, moves)
    trace = explain(w, h, pixels, args.at, depths) if args.at else None
    with new_directory(args.out) as out:
        deep.write(out/"merged.deep.json.gz", w, h, pixels)
        flat = np.array([deep.evaluate(p)[0] for p in pixels], dtype=np.float64).reshape(h,w,4)
        np.save(out/"linear.npy", flat, allow_pickle=False)
        display(flat).save(out/"flat.png", srgb=0)
        if trace:
            write_json(out/"trace.json", trace)
    print(f"{args.out}  ·  {w} × {h}  ·  {sum(map(len,pixels)):,} deep samples")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compose", help="merge layers, shift sources, cut opaque holdouts, export")
    c.add_argument("inputs", nargs="+", metavar="DEEP")
    c.add_argument("-o", "--out", required=True, help="new directory for the bundle")
    c.add_argument("--move", nargs=2, default=[], action="append", metavar=("SOURCE_ID","DZ"))
    c.add_argument("--holdout", default=[], action="append", metavar="DEEP")
    c.add_argument("--at", nargs=2, type=int, metavar=("X","Y"), help="include this pixel trace")
    t = sub.add_parser("trace", help="inspect one ray in a source or reopened deep image")
    t.add_argument("input")
    t.add_argument("x", type=int)
    t.add_argument("y", type=int)
    t.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="generate original light-box, fog, plate and fence deep layers")
    d.add_argument("-o", "--out", required=True, help="new directory for source images")
    args = parser.parse_args()
    try:
        if args.cmd == "compose":
            run_compose(args)
        elif args.cmd == "demo":
            from demo import create
            with new_directory(args.out) as out:
                create(out)
            print(f"{args.out}  ·  5 source layers")
        else:
            w, h, pixels = deep.read(args.input)
            if not (0 <= args.x < w and 0 <= args.y < h):
                raise ValueError(f"pixel ({args.x},{args.y}) outside {w} × {h}")
            p = args.y*w+args.x
            pixels[p] = deep.split(pixels[p])
            report = explain(w, h, pixels, (args.x,args.y))
            if args.json:
                print(json.dumps(report, indent=2, allow_nan=False))
            else:
                print(f"pixel ({args.x},{args.y})     linear premultiplied RGBA")
                print("      z → back      source(s)             T in → T out      added R / G / B / A")
                for row in report["steps"]:
                    added = " / ".join(f"{c:.5f}" for c in row["add_rgba"])
                    print(f"{row['z']:7.3f} → {row['back']:<7.3f} {','.join(row['ids']):<20} "
                          f"{row['transmission_in']:.5f} → {row['transmission_out']:.5f}    {added}")
                print("result    "+" / ".join(f"{c:.6f}" for c in report["linear_premultiplied_rgba"]))
    except (ValueError, OSError, EOFError, OverflowError) as e:
        print(f"depth-seams: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
