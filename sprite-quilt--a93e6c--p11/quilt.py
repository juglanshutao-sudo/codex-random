#!/usr/bin/env python3
"""Sprite Quilt: compile and restore ordered RGBA sprite projects."""
import argparse
import base64
from contextlib import contextmanager
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import zlib

from PIL import Image, ImageChops

PROJECT = "sprite-quilt/project-1"
BUNDLE = "sprite-quilt/atlas-1"
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low, high, field):
    require(type(value) is int and low <= value <= high, f"{field} must be an integer in {low}..{high}")
    return value


def vector(value, length, low, high, field):
    require(isinstance(value, list) and len(value) == length, f"invalid {field}")
    return tuple(integer(n, low, high, field) for n in value)


def read_json(path, schema):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(data, dict) and data.get("format") == schema, f"{path}: expected {schema}")
    return data


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@contextmanager
def fresh_dir(destination):
    require(not destination.exists() and not destination.is_symlink(), f"{destination} exists; choose a fresh output directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "files"
        stage.mkdir()
        yield stage
        os.rename(stage, destination)


def load_png(path, size=None):
    with Image.open(path) as im:
        require(im.format == "PNG" and im.n_frames == 1, f"{path}: expected one static PNG")
        require(max(im.size) <= 4096, f"{path}: canvas exceeds 4096 px")
        require(size is None or size == im.size, f"{path}: expected {size}, got {im.size}")
        return im.convert("RGBA")


def entries(data):
    frames = data["frames"]
    require(isinstance(frames, list) and 1 <= len(frames) <= 4096, "expected 1..4096 frames")
    for row in frames:
        require(isinstance(row, dict) and isinstance(row.get("name"), str) and row["name"], "missing frame name")
        integer(row["ms"], 1, 65535, "ms")
    return frames


def load_sources(path):
    data = read_json(path, PROJECT)
    size = vector(data["canvas"], 2, 1, 4096, "canvas")
    frames = entries(data)
    images = []
    for row in frames:
        filename = row["file"]
        require(isinstance(filename, str), "expected a relative PNG filename")
        target = (path.parent / filename).resolve()
        require(not Path(filename).is_absolute() and target.is_relative_to(path.parent.resolve()), "frame outside project")
        images.append(load_png(target, size))
    return frames, images


def write_project(directory, rows, images):
    files = []
    for i, (row, image) in enumerate(zip(rows, images, strict=True)):
        name = f"f{i+1:04}.png"
        image.save(directory / name)
        files.append(dict(name=row["name"], ms=row["ms"], file=name))
    write_json(directory / "quilt.json", dict(format=PROJECT, canvas=images[0].size, frames=files))


def split_pixels(im):
    # Threshold only the mask. Semi-transparent source channels remain exact.
    mask = im.getchannel("A").point([0] + [255] * 255)
    zero = Image.new("RGBA", im.size)
    visible = Image.composite(im, zero, mask)
    hidden = Image.composite(zero, im, mask).convert("RGB")
    extra = {}
    if hidden.getbbox():
        extra["hidden_rgb"] = base64.b64encode(zlib.compress(hidden.tobytes(), 9)).decode("ascii")
    return visible, mask.getbbox(), extra


def shelves(sizes, side):
    # Even a transparent frame consumes a timeline slot; it consumes no tile.
    if not sizes:
        return (1, 1), []
    items = sorted(enumerate(sizes), key=lambda entry: (-entry[1][1], -entry[1][0], entry[0]))
    min_width = max(w + 2 for w, h in sizes)
    require(min_width <= side and max(h+2 for w,h in sizes) <= side, "tile plus gutter exceeds max-side")
    full_width = min(side, sum(w + 2 for w, h in sizes))
    # Probe at most 67 shelf widths, including square-area estimate and both endpoints.
    mid = max(min_width, min(full_width, math.isqrt(sum((w+2)*(h+2) for w,h in sizes))))
    step = max(1, math.ceil((full_width-min_width)/64))
    widths = sorted({mid,full_width,*range(min_width,full_width+1,step)})
    best = None
    for width in widths:
        rows = []
        placements = [None] * len(items)
        height = 0
        for index, (w,h) in items:
            row = next((r for r in rows if r[0]+w+2 <= width), None)
            if row is None:
                row = [0,height]
                rows.append(row)
                height += h+2
            placements[index] = [row[0]+1, row[1]+1,w,h]
            row[0] += w+2
        used = max(r[0] for r in rows)
        score = (used*height,max(used,height),used)
        if height <= side and (best is None or score < best[0]):
            best = score, (used,height), placements
    require(best is not None, "shelf packing did not fit; increase --max-side")
    return best[1], best[2]


def chunk(out, kind, data):
    out.write(struct.pack(">I",len(data)) + kind + data + struct.pack(">I",zlib.crc32(kind+data)))


def write_preview(path, frames, images):
    w,h = images[0].size
    with path.open("wb") as out:
        out.write(SIGNATURE)
        chunk(out, b"IHDR", struct.pack(">IIBBBBB",w,h,8,6,0,0,0))
        chunk(out, b"acTL", struct.pack(">II",len(frames),0))
        seq = 0
        for i, (row,im) in enumerate(zip(frames,images,strict=True)):
            chunk(out,b"fcTL",struct.pack(">IIIIIHHBB",seq,w,h,0,0,row["ms"],1000,0,0))
            seq += 1
            raw = im.tobytes()
            stride = w*4
            payload = zlib.compress(b"".join(b"\0"+raw[j:j+stride] for j in range(0,len(raw),stride)))
            if i:
                chunk(out,b"fdAT",struct.pack(">I",seq)+payload)
                seq += 1
            else:
                chunk(out,b"IDAT",payload)
        chunk(out,b"IEND",b"")


def paste_tile(sheet, tile, x, y, extrude):
    sheet.paste(tile, (x, y))
    if not extrude:
        return
    w, h = tile.size
    for src, target in [
        ((0, 0, w, 1), (x, y-1)), ((0, h-1, w, h), (x, y+h)),
        ((0, 0, 1, h), (x-1, y)), ((w-1, 0, w, h), (x+w, y)),
    ]:
        sheet.paste(tile.crop(src), target)
    for dx, sx in [(-1, 0), (w, w-1)]:
        for dy, sy in [(-1, 0), (h, h-1)]:
            sheet.putpixel((x+dx, y+dy), tile.getpixel((sx, sy)))


def compile_project(path, output, side, extrude=False):
    frames, images = load_sources(path)
    tiles, lookup, timeline = [], {}, []
    for row, im in zip(frames, images, strict=True):
        visible, box, extra = split_pixels(im)
        record = dict(name=row["name"], ms=row["ms"], tile=None, offset=[0,0],
                      rgba_sha256=sha256(im.tobytes()).hexdigest(), **extra)
        if box:
            tile = visible.crop(box)
            key = (tile.size,tile.tobytes())
            if key not in lookup:
                lookup[key] = len(tiles)
                tiles.append(tile)
            record.update(tile=lookup[key], offset=list(box[:2]))
        timeline.append(record)
    size, rects = shelves([im.size for im in tiles], side)
    atlas = Image.new("RGBA",size)
    for rect,tile in zip(rects,tiles,strict=True):
        paste_tile(atlas, tile, rect[0], rect[1], extrude)
    with fresh_dir(output) as stage:
        atlas.save(stage / "atlas.png")
        write_json(stage / "atlas.json", dict(format=BUNDLE, canvas=images[0].size, sheet=size,
                   atlas_sha256=sha256(atlas.tobytes()).hexdigest(), tiles=rects, frames=timeline))
        write_preview(stage / "preview.png",frames,images)
    print(f"{len(frames)} frames, {len(tiles)} tiles, {size[0]} × {size[1]} atlas, {sum(r['ms'] for r in frames)} ms")


def residual_rgb(text, size):
    data = base64.b64decode(text, validate=True)
    limit = math.prod(size)*3
    decoder = zlib.decompressobj()
    raw = decoder.decompress(data,limit+1)
    require(len(raw) == limit and decoder.eof and not decoder.unused_data, "invalid hidden RGB length or stream")
    return Image.frombytes("RGB",size,raw)


def reconstruct(folder):
    data = read_json(folder / "atlas.json",BUNDLE)
    size = vector(data["canvas"],2,1,4096,"canvas")
    sheet = vector(data["sheet"],2,1,4096,"sheet")
    atlas = load_png(folder / "atlas.png",sheet)
    require(sha256(atlas.tobytes()).hexdigest() == data["atlas_sha256"], "atlas checksum mismatch")
    tiles = []
    for value in data["tiles"]:
        x,y,w,h = vector(value,4,0,max(sheet),"tile rectangle")
        require(w and h and x+w <= sheet[0] and y+h <= sheet[1],"tile outside atlas")
        tiles.append(atlas.crop((x,y,x+w,y+h)))
    images = []
    frames = entries(data)
    for i, row in enumerate(frames,1):
        image = Image.new("RGBA",size)
        x,y = vector(row["offset"],2,0,max(size),"offset")
        if row["tile"] is not None:
            tile = tiles[integer(row["tile"],0,len(tiles)-1,"tile")]
            require(x+tile.width <= size[0] and y+tile.height <= size[1], "tile outside canvas")
            image.paste(tile,(x,y))
        else:
            require((x,y) == (0,0),"empty frame offset must be zero")
        if "hidden_rgb" in row:
            rgb = ImageChops.add(image.convert("RGB"),residual_rgb(row["hidden_rgb"],size))
            rgb.putalpha(image.getchannel("A"))
            image = rgb
        require(sha256(image.tobytes()).hexdigest() == row["rgba_sha256"],f"frame {i} checksum mismatch")
        images.append(image)
    return frames, images


def verify(folder, source):
    frames,images = reconstruct(folder)
    if source:
        original, originals = load_sources(source)
        require([(r["name"],r["ms"]) for r in frames] == [(r["name"],r["ms"]) for r in original],"source timeline mismatch")
        for i, (a,b) in enumerate(zip(images,originals,strict=True),1):
            require(a.size == b.size and a.tobytes() == b.tobytes(),f"frame {i}: source pixel mismatch")
    with Image.open(folder / "preview.png") as preview:
        require(preview.format == "PNG" and preview.n_frames == len(frames) and preview.info.get("loop") == 0,"APNG timeline mismatch")
        for i,(im,row) in enumerate(zip(images,frames,strict=True)):
            preview.seek(i)
            require(im.size == preview.size and im.tobytes() == preview.convert("RGBA").tobytes(), f"APNG frame {i+1}: pixel mismatch")
            duration = preview.info.get("duration")
            # Pillow converts the PNG fraction to milliseconds through binary floats.
            # A distinct 16-bit APNG fraction differs from any integer ms by >= 1/65535 ms.
            require(duration is not None and math.isclose(duration, row["ms"], rel_tol=0, abs_tol=1e-8),
                    f"APNG frame {i+1}: duration mismatch")
    print(f"Verified {len(frames)} RGBA frames and delays" + (" against source, atlas and APNG." if source else " against atlas and APNG."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd",required=True)
    p = sub.add_parser("new",help="import PNG files in argument order")
    p.add_argument("output",type=Path)
    p.add_argument("png",nargs="+",type=Path)
    p.add_argument("--ms",type=int,default=100)
    p = sub.add_parser("build",help="compile an editable project to a fresh directory")
    p.add_argument("project",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--max-side",type=int,default=2048)
    p.add_argument("--extrude", action="store_true", help="extend edge RGBA into the one-pixel texture gutter")
    p = sub.add_parser("restore",help="expand atlas + timeline to editable PNG files")
    p.add_argument("bundle",type=Path)
    p.add_argument("output",type=Path)
    p = sub.add_parser("check",help="decode atlas and APNG, optionally compare original project")
    p.add_argument("bundle",type=Path)
    p.add_argument("--source",type=Path)
    a = parser.parse_args()
    if a.cmd == "new":
        integer(a.ms,1,65535,"ms")
        integer(len(a.png),1,4096,"frame count")
        imgs = []
        for f in a.png:
            imgs.append(load_png(f,imgs[0].size if imgs else None))
        rows = [dict(name=p.stem,ms=a.ms) for p in a.png]
        with fresh_dir(a.output) as stage:
            write_project(stage,rows,imgs)
    elif a.cmd == "build":
        compile_project(a.project,a.output,integer(a.max_side,1,4096,"max-side"), a.extrude)
    elif a.cmd == "restore":
        rows,imgs = reconstruct(a.bundle)
        with fresh_dir(a.output) as stage:
            write_project(stage,rows,imgs)
    else:
        verify(a.bundle,a.source)


if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,zlib.error) as error:
        sys.exit(f"quilt: {error}")
