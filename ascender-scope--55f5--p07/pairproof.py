#!/usr/bin/env python3
"""Measure actual ink collisions between two selected characters on consecutive baselines."""
import argparse
import json
from pathlib import Path
import sys

from fontTools.ttLib import TTFont, TTLibError
from PIL import Image, ImageChops, ImageDraw, ImageFont, features

from ascenderscope import metric_windows, encoding_labels


def raster_pair(path, upper, lower, policy, ppem, dx, face=0, png=None):
    if any(len(s) != 1 for s in (upper, lower)):
        raise ValueError("supply exactly one mapped Unicode character per line")
    if not 4 <= ppem <= 512 or abs(dx) > 2048:
        raise ValueError("use 4–512 ppem and a horizontal offset within ±2048 pixels")
    with TTFont(path, fontNumber=face) as font:
        if "fvar" in font:
            raise ValueError("select a static instance")
        actual = {cp for labels in encoding_labels(font)[0].values() for cp in labels}
        for char in (upper, lower):
            if f"U+{ord(char):04X}" not in actual:
                raise ValueError(f"no supported Unicode mapping for U+{ord(char):04X}")
        windows = metric_windows(font)
        if policy not in windows or policy == "win":
            raise ValueError("choose an available hhea or typo baseline policy")
        ascent, descent, gap = windows[policy]
        units = font["head"].unitsPerEm
    advance = round((ascent - descent + gap) * ppem / units)
    if advance <= 0:
        raise ValueError("non-positive rounded baseline separation")
    renderer = ImageFont.truetype(str(path), ppem, index=face, layout_engine=ImageFont.Layout.BASIC)
    placements = ((upper, 0, 0), (lower, dx, advance))
    boxes = []
    for char, x, y in placements:
        l, t, r, b = renderer.getbbox(char, anchor="ls")
        boxes.append((l + x, t + y, r + x, b + y))
    left, top = min(b[0] for b in boxes)-2, min(b[1] for b in boxes)-2
    size = (max(b[2] for b in boxes)-left+2, max(b[3] for b in boxes)-top+2)
    if size[0] * size[1] > 8_000_000:
        raise ValueError("combined glyph bounds exceed the supported proof canvas")
    masks = []
    for char, x, y in placements:
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).text((x-left,y-top), char, font=renderer, anchor="ls", fill=255)
        masks.append(mask)
    overlap = ImageChops.darker(*masks)
    if png is not None:
        image = Image.new("RGB", size, "#f8f4e9")
        for mask, color in zip(masks, ("#2255aa", "#dd8922")):
            image.paste(color, mask=mask)
        image.paste("#b32152", mask=overlap)
        # Exclusive creation also protects input aliases (symlink and hard link).
        with Path(png).open("xb") as stream:
            try:
                image.save(stream, format="PNG")
            except Exception:
                Path(png).unlink(missing_ok=True)
                raise
    a,b = (mask.getbbox() for mask in masks)
    return dict(policy=policy, characters=[upper, lower], ppem=ppem, offset_px=dx,
                baseline_step_px=advance, freetype=features.version("freetype2"),
                raster_vertical_overlap_rows=max(0,min(a[3],b[3])-max(a[1],b[1])) if a and b else 0,
                shared_ink_pixels=sum(overlap.histogram()[1:]), canvas_size=list(size),
                ink_threshold="both grayscale coverages > 0")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("font", type=Path)
    p.add_argument("upper")
    p.add_argument("lower")
    p.add_argument("--policy", choices=["hhea","typo"], default="typo")
    p.add_argument("--ppem", type=int, default=64)
    p.add_argument("--dx", type=int, default=0)
    p.add_argument("--face", type=int, default=0)
    p.add_argument("--png", type=Path)
    args = p.parse_args()
    try:
        result = raster_pair(args.font,args.upper,args.lower,args.policy,args.ppem,args.dx,args.face,args.png)
    except (OSError, TTLibError, ValueError, IndexError, KeyError) as exc:
        p.exit(2, f"pairproof: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
