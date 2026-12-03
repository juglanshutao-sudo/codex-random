#!/usr/bin/env python3
"""Export full-resolution PNG proofs plus the Android padding box at one density."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageDraw

from allocation import place_runs
from aapt_compare import compare

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
MAX_SIDE = 4096
MAX_PIXELS = 8_000_000
MAX_REGIONS = 127


def load_source(path):
    with path.open("rb") as stream:
        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("expected a PNG source")
        # Compiled resources have no marker border. Reject even a coincidentally
        # legal-looking outer row. verify() below checks the PNG data separately.
        while header := stream.read(8):
            if len(header) != 8:
                raise ValueError("truncated PNG chunk header")
            length, kind = int.from_bytes(header[:4], "big"), header[4:]
            if kind == b"npTc":
                raise ValueError("compiled npTc resource: use the original bordered .9.png")
            if kind == b"IEND":
                break
            stream.seek(length + 4, 1)
    with Image.open(path) as original:
        w, h = original.size
        if min(w, h) < 3 or max(w, h) > MAX_SIDE or w * h > MAX_PIXELS:
            raise ValueError(f"unsupported bordered source size {w}x{h}")
        if getattr(original, "n_frames", 1) != 1:
            raise ValueError("expected a single PNG frame")
        original.verify()
    with Image.open(path) as original:
        return original.convert("RGBA")


def parse_border(image):
    w, h = image.size
    pixels = image.load()
    transparent = pixels[0, 0][3] == 0

    def neutral(color):
        return color[3] == 0 if transparent else color == WHITE

    for pt in ((0, 0), (w-1, 0), (0, h-1), (w-1, h-1)):
        if not neutral(pixels[pt]):
            raise ValueError(f"invalid corner at source {pt}: {pixels[pt]}")

    def runs(edge, points):
        sections = []
        for index, pt in enumerate(points):
            color = pixels[pt]
            if color == BLACK:
                if sections and sections[-1][1] == index:
                    sections[-1][1] += 1
                else:
                    sections.append([index, index + 1])
            elif not neutral(color):
                raise ValueError(f"invalid {edge} marker at source {pt}: {color}")
        if edge in ("right", "bottom") and len(sections) > 1:
            raise ValueError(f"fragmented content on {edge}, second run starts at border offset {sections[1][0]+1}")
        return sections

    x = runs("top", ((i, 0) for i in range(1, w-1)))
    y = runs("left", ((0, i) for i in range(1, h-1)))
    content_x = runs("bottom", ((i, h-1) for i in range(1, w-1)))
    content_y = runs("right", ((w-1, i) for i in range(1, h-1)))

    def padding(content, stretches, length):
        intervals = content or stretches
        if not intervals:
            return 0, 0, "full axis"
        return intervals[0][0], length - intervals[-1][1], "marked" if content else "stretch envelope"

    # A fixed-only axis occupies one row or column of the output grid.
    def segments(stretch, length):
        if not stretch:
            return 1
        return 2 * len(stretch) - 1 + (stretch[0][0] > 0) + (stretch[-1][1] < length)

    columns, rows = segments(x, w-2), segments(y, h-2)
    if columns * rows > MAX_REGIONS:
        raise ValueError(f"source grid {columns} x {rows} = {columns*rows} regions exceeds "
                         f"9-patch handoff limit {MAX_REGIONS}; combine adjacent stretch sections")
    l, r, hx = padding(content_x, x, w-2)
    t, b, hy = padding(content_y, y, h-2)
    return {"size": [w-2, h-2], "stretch_x": x, "stretch_y": y,
            "region_grid_xy": [columns, rows], "region_count": columns * rows,
            "frame": "transparent" if transparent else "white",
            "padding_ltrb": [l, t, r, b], "padding_from_xy": [hx, hy]}


def axis_plan(size, runs, target, name):
    if not runs:
        if target == size:
            return [("fixed", 0, size, 0, size)]
        raise ValueError(f"{name} has no stretch marks: target must be {size}, got {target}")
    try:
        return place_runs(size, runs, target)
    except ValueError as exc:
        raise ValueError(f"{name}: {exc}") from exc


def render_axis(image, spans, horizontal):
    w, h = image.size
    extent = spans[-1][-1]
    result = Image.new("RGBA", (extent, h) if horizontal else (w, extent))
    for _, start, end, dest, stop in spans:
        if stop == dest:
            continue
        box = (start, 0, end, h) if horizontal else (0, start, w, end)
        piece = image.crop(box)
        if stop - dest != end - start:
            size = (stop-dest, h) if horizontal else (w, stop-dest)
            piece = piece.resize(size, Image.Resampling.NEAREST)
        result.paste(piece, (dest, 0) if horizontal else (0, dest))
    return result


def render(body, info, size):
    w, h = size
    xp = axis_plan(body.width, info["stretch_x"], w, "width")
    yp = axis_plan(body.height, info["stretch_y"], h, "height")
    # Choose the smaller intermediate bitmap.
    if w * body.height <= h * body.width:
        pixels = render_axis(render_axis(body, xp, True), yp, False)
    else:
        pixels = render_axis(render_axis(body, yp, False), xp, True)
    l, t, r, b = info["padding_ltrb"]
    rect = [l, t, w-r, h-b] if l < w-r and t < h-b else None
    entry = {"size": list(size), "x_plan": xp, "y_plan": yp, "content_ltrb": rect}
    if rect is None:
        entry["warning"] = "fixed padding leaves no positive-area content box"
    return pixels, entry


def export(source, sizes, destination, aapt2=None):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}. Choose a new directory")
    image = load_source(source)
    info = parse_border(image)
    body = image.crop((1, 1, image.width-1, image.height-1))
    manifest = {"schema": 1, "source": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "coordinates": "half-open, origin top-left, source border excluded",
                "plan_columns": ["kind", "source_start", "source_end", "dest_start", "dest_end"],
                "source_geometry": info, "proofs": []}
    if aapt2 is not None:
        manifest["compiler_check"] = compare(aapt2, source, info)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".nineproof-") as stage:
        folder = Path(stage) / "batch"
        folder.mkdir()
        for w, h in sizes:
            pixels, entry = render(body, info, (w, h))
            name = f"{w}x{h}"
            entry["image"] = name + ".png"
            entry["overlay"] = name + "-content.png"
            pixels.save(folder / entry["image"])
            rect = entry["content_ltrb"]
            if rect:
                l, t, r, b = rect
                draw = ImageDraw.Draw(pixels)
                draw.rectangle((l, t, r-1, b-1), outline=(222, 17, 121, 255))
            pixels.save(folder / entry["overlay"])
            manifest["proofs"].append(entry)
        (folder / "proof.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        folder.rename(destination)
    return manifest


def size_arg(value):
    match = re.fullmatch(r"([1-9][0-9]{0,3})[xX]([1-9][0-9]{0,3})", value)
    if match:
        w, h = map(int, match.groups())
        if max(w, h) <= MAX_SIDE and w*h <= MAX_PIXELS:
            return w, h
    raise argparse.ArgumentTypeError("expected positive WIDTHxHEIGHT, up to 4096 per side and 8 MP")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("sizes", nargs="+", type=size_arg, metavar="WIDTHxHEIGHT")
    parser.add_argument("--out", required=True, type=Path, help="new directory for the entire proof batch")
    parser.add_argument("--aapt2", metavar="EXECUTABLE",
                        help="compile at mdpi and cross-check the npTc stretch cuts, padding, and cell count")
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.sizes))
    try:
        result = export(args.source, sizes, args.out, args.aapt2)
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        parser.exit(2, f"nineproof: {exc}\n")
    if "compiler_check" in result:
        print(f'{result["compiler_check"]["version"]}: compiled mdpi geometry matches')
    for item in result["proofs"]:
        print(f'{item["image"]}  content {item["content_ltrb"] or "empty"}')
    print(f'{args.out}/proof.json')


if __name__ == "__main__":
    main()
