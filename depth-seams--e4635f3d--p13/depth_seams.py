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
import session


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


def scene_images(inputs, holdouts):
    images = [deep.read(path, for_composition=True) for path in inputs]
    cutters = [deep.read(path, for_composition=True) for path in holdouts]
    w, h = images[0][:2]
    if any(im[:2] != (w, h) for im in images+cutters):
        raise ValueError("input dimensions differ; all images must share a pixel grid")
    return images, cutters


def cut_ray(samples, mask, moves):
    if any(s["kind"] != "surface" or s["rgba"][3] != 1 for s in mask):
        raise ValueError("holdout requires fully opaque surfaces or empty pixels")
    shifted_mask = shift(mask, moves)
    cutoff = min((s["z"] for s in shifted_mask), default=None)
    shifted = shift(samples, moves)
    return deep.split(shifted, cutoff), cutoff, shifted, shifted_mask


def compose(inputs, holdouts, moves):
    images, cutters = scene_images(inputs, holdouts)
    return compose_pixels(images, cutters, moves)


def compose_pixels(images, cutters, moves):
    w, h = images[0][:2]
    seen = set()
    result, depths = [], []
    for p in range(w*h):
        samples = [s for _, _, image in images for s in image[p]]
        mask = [s for _, _, image in cutters for s in image[p]]
        try:
            if moves:
                for s in samples + mask:
                    seen.update([s["id"]] if s["kind"] == "surface" else [m["id"] for m in s["media"]])
            ray, cutoff, _, _ = cut_ray(samples, mask, moves)
            result.append(ray)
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


def offsets(base, edits):
    moves = base.copy()
    used = set()
    for sid, number in edits:
        if sid in used:
            raise ValueError(f"duplicate move for {sid}")
        used.add(sid)
        moves[sid] = deep.finite(moves.get(sid, 0.) + float(number), "total shift")
    return moves


def inspect_pixel(images, cutters, moves, xy):
    x, y = xy
    w, h = images[0][:2]
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError(f"pixel ({x},{y}) outside {w} × {h}")
    p = y*w+x
    inputs = [s for _, _, image in images for s in image[p]]
    masks = [s for _, _, image in cutters for s in image[p]]
    ray, cutoff, shifted, shifted_masks = cut_ray(inputs, masks, moves)
    rgba, steps = deep.evaluate(ray, True)
    candidates = []
    for sample in shifted:
        ids = [sample["id"]] if sample["kind"] == "surface" else [m["id"] for m in sample["media"]]
        z, back = sample["z"], sample.get("back", sample["z"])
        state = "kept"
        if cutoff is not None and z >= cutoff:
            state = "removed"
        elif cutoff is not None and back > cutoff:
            state = "trimmed"
        candidates.append(dict(ids=ids, kind=sample["kind"], z=z, back=back, holdout_test=state))
    return dict(pixel=[x,y], linear_premultiplied_rgba=rgba, steps=steps, holdout_depth=cutoff,
                holdout_surfaces=[dict(id=s["id"], z=s["z"]) for s in shifted_masks],
                candidates=candidates)


def comparison(before, after):
    return dict(before=before, after=after, delta_linear_rgba=[
        a-b for a,b in zip(after["linear_premultiplied_rgba"], before["linear_premultiplied_rgba"])])


def run_probe(args):
    root, recipe = session.load(args.session)
    paths = session.verified_paths(root, recipe)
    images, cutters = scene_images(paths["inputs"], paths["holdouts"])
    moves = offsets(recipe["moves"], args.move)
    requested = {sid for sid,_ in args.move}
    if requested:
        for _, _, pixels in images+cutters:
            for ray in pixels:
                for sample in ray:
                    requested.difference_update([sample["id"]] if sample["kind"] == "surface"
                                                else (m["id"] for m in sample["media"]))
        if requested:
            raise ValueError(f"no sample with id {', '.join(sorted(requested))}")
    xy=(args.x,args.y)
    before=inspect_pixel(images, cutters, recipe["moves"], xy)
    after=inspect_pixel(images, cutters, moves, xy)
    report=comparison(before,after)
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print(f"pixel {xy} · source-space audition")
    for label, state in (("current",before),("proposed",after)):
        print(f"{label}   holdout z = {state['holdout_depth']}")
        for item in state["candidates"]:
            print(f"  {','.join(item['ids']):<20}  {item['z']:g} .. {item['back']:g}    {item['holdout_test']}")
        print("  RGBA  "+" / ".join(f"{v:.6f}" for v in state["linear_premultiplied_rgba"]))
    print("change  "+" / ".join(f"{v:+.6f}" for v in report["delta_linear_rgba"]))


def run_compose(args):
    base = session.load(args.session) if args.cmd == "edit" else None
    with new_directory(args.out) as out:
        recipe, staged = session.stage(out, args.inputs, args.holdout, base)
        previous = recipe["moves"]
        recipe["moves"] = offsets(previous, args.move)
        images, cutters = scene_images(staged["inputs"], staged["holdouts"])
        w, h, pixels, _ = compose_pixels(images, cutters, recipe["moves"])
        trace = None
        if args.at:
            trace = inspect_pixel(images, cutters, recipe["moves"], args.at)
            if base:
                old_recipe = base[1]
                before = inspect_pixel(images[:len(old_recipe["inputs"])],
                                       cutters[:len(old_recipe["holdouts"])], previous, args.at)
                trace["before_edit"] = before
                trace["delta_linear_rgba"] = comparison(before, trace)["delta_linear_rgba"]
        marked = dict(holdout_applied=bool(staged["holdouts"]), session="session.json")
        deep.write(out/"merged.deep.json.gz", w, h, pixels, product=marked)
        write_json(out/"session.json", recipe)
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
    e = sub.add_parser("edit", help="reopen an editable bundle, restore source layers and recompute cuts")
    e.add_argument("session", help="bundle directory or its session.json")
    e.add_argument("--add", dest="inputs", action="append", default=[], metavar="DEEP",
                   help="insert a new layer into the original scene")
    for op in (c,e):
        op.add_argument("-o", "--out", required=True, help="new directory for the bundle")
        op.add_argument("--move", nargs=2, default=[], action="append", metavar=("SOURCE_ID","DZ"))
        op.add_argument("--holdout", default=[], action="append", metavar="DEEP")
        op.add_argument("--at", nargs=2, type=int, metavar=("X","Y"), help="include this pixel trace")
    q = sub.add_parser("probe", help="audition a depth edit on one ray from the original layers")
    q.add_argument("session")
    q.add_argument("x", type=int)
    q.add_argument("y", type=int)
    q.add_argument("--move", nargs=2, default=[], action="append", metavar=("SOURCE_ID","DZ"))
    q.add_argument("--json", action="store_true")
    t = sub.add_parser("trace", help="inspect one ray in a source or reopened deep image")
    t.add_argument("input")
    t.add_argument("x", type=int)
    t.add_argument("y", type=int)
    t.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="generate original light-box, fog, plate and fence deep layers")
    d.add_argument("-o", "--out", required=True, help="new directory for source images")
    args = parser.parse_args()
    try:
        if args.cmd in ("compose", "edit"):
            run_compose(args)
        elif args.cmd == "probe":
            run_probe(args)
        elif args.cmd == "demo":
            from demo import create
            with new_directory(args.out) as out:
                create(out)
            print(f"{args.out}  ·  5 source layers")
        else:
            product = {}
            w, h, pixels = deep.read(args.input, metadata=product)
            if not (0 <= args.x < w and 0 <= args.y < h):
                raise ValueError(f"pixel ({args.x},{args.y}) outside {w} × {h}")
            p = args.y*w+args.x
            pixels[p] = deep.split(pixels[p])
            report = explain(w, h, pixels, (args.x,args.y))
            if product:
                report["product"] = product
            if args.json:
                print(json.dumps(report, indent=2, allow_nan=False))
            else:
                if product.get("holdout_applied"):
                    print("Holdout baked into this product. Reopen session.json to edit its sources.")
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
