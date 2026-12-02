"""Command-line workshop for The Pleated Hour."""
import argparse
import csv
import json
import hashlib
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

import numpy as np
from PIL import Image, UnidentifiedImageError

from dance import create_movie
from slits import expose, plan


def read_score(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("score must be a JSON object")
    return value


def validate_scan(score):
    width = score.get("width")
    if type(width) is not int or not 2 <= width <= 16384:
        raise ValueError("scan width must be an integer in 2..16384")
    knots = np.array(score["knots"], dtype=float)
    if (knots.ndim != 2 or knots.shape[1] != 4 or len(knots) < 2 or not np.isfinite(knots).all()
            or np.any(knots < 0) or np.any(knots > 1) or knots[0,0] != 0 or knots[-1,0] != 1
            or not np.all(np.diff(knots[:,0]) > 0)):
        raise ValueError("each knot needs four values in 0..1; output phases must increase from 0 to 1")


def frame_order(path):
    pieces = re.split(r"(\d+)", path.name.casefold())
    return [int(s) if i % 2 else s for i,s in enumerate(pieces)], path.name


def rgb(image):
    # Composite transparency on solid black for both animated and still inputs.
    rgba = image.convert("RGBA")
    out = Image.new("RGB", rgba.size)
    out.paste(rgba, mask=rgba.getchannel("A"))
    return np.asarray(out)


def source_frames(src):
    if src.is_dir():
        files = sorted((p for p in src.iterdir() if p.is_file() and p.suffix.lower()
                        in {".png",".jpg",".jpeg"}), key=frame_order)
        if not files:
            raise ValueError("folder contains no PNG/JPEG frames")
        with Image.open(files[0]) as im:
            size = im.size
        def stills():
            for path in files:
                with Image.open(path) as frame:
                    if getattr(frame,"n_frames",1) != 1:
                        raise ValueError(f"{path.name}: expected a still image")
                    yield rgb(frame)
        return size, [p.name for p in files], stills()
    with Image.open(src) as im:
        if im.format != "GIF":
            raise ValueError("expected a GIF file or a PNG/JPEG directory")
        size, count = im.size, im.n_frames
    def animation():
        with Image.open(src) as frame:
            for i in range(count):
                frame.seek(i)
                yield rgb(frame)
    return size, [src.name]*count, animation()


def scan(src, score_file, dest):
    score = read_score(score_file)
    validate_scan(score)
    (width,height), names, frames = source_frames(src)
    if height * score["width"] > 48_000_000:
        raise ValueError("edition exceeds 48 million output pixels")
    unit = score.get("time_unit","frame index")
    durations = None
    if unit == "elapsed_ms":
        durations = score.get("durations_ms")
        if not src.is_dir():
            native_durations = []
            with Image.open(src) as gif:
                for i in range(gif.n_frames):
                    gif.seek(i)
                    native_durations.append(gif.info.get("duration"))
            if durations is not None and durations != native_durations:
                raise ValueError("explicit durations differ from source GIF delays")
            durations = native_durations
        if not isinstance(durations,list) or len(durations) != len(names) or any(
                type(d) is not int or d <= 0 for d in durations):
            raise ValueError("elapsed_ms needs a positive integer duration for every frame")
    elif unit != "frame index":
        raise ValueError("time_unit must be frame index or elapsed_ms")
    strips = plan(score,width,len(names),durations)
    sources = []
    def fingerprinted():
        for name, frame in zip(names, frames, strict=True):
            sources.append({"name":name, "decoded_rgb_sha256":hashlib.sha256(frame.tobytes()).hexdigest()})
            yield frame
    picture = expose(fingerprinted(),strips,width,height,len(names))
    with TemporaryDirectory(dir=dest.parent) as tmp:
        edition = Path(tmp) / "edition"
        edition.mkdir()
        Image.fromarray(picture).save(edition/"print.png")
        with (edition/"map.csv").open("w",encoding="utf-8",newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["output_x","frame_index","filename","source_x_top","source_x_bottom"])
            for x,(index,top,bottom) in enumerate(strips):
                writer.writerow([x,index,names[index],top,bottom])
        receipt = {"format":2, "sources":sources,"source_size":[width,height],"frame_count":len(names),
                   "time_unit":unit,"scan":score}
        if durations is not None:
            receipt["durations_ms"] = durations
        receipt["output_sha256"] = {name:hashlib.sha256((edition/name).read_bytes()).hexdigest()
                                    for name in ("print.png","map.csv")}
        (edition/"recipe.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
        if dest.exists():
            raise FileExistsError(f"destination exists: {dest}")
        edition.rename(dest)


def dance(score_file, dest):
    if dest.suffix.lower() != ".gif":
        raise ValueError("dance output filename must end in .gif")
    with NamedTemporaryFile(dir=dest.parent) as tmp:
        create_movie(read_score(score_file),tmp.name)
        os.link(tmp.name,dest)


def verify_receipt(original, replay):
    version = original.get("format")
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unknown edition format")
    if version == 1:
        # Old editions recorded geometry and frame-index timing, before source hashes existed.
        fields = ("source_size", "frame_count", "time_unit", "scan")
        if replay["time_unit"] != "frame index" or "durations_ms" in replay["scan"]:
            raise ValueError("legacy editions require frame-index timing")
        expected = {"format": 1, **{key: replay[key] for key in fields}}
    else:
        expected = replay
    if json.dumps(original, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("source, exposure settings or edition fingerprint differs")


def main():
    parser = argparse.ArgumentParser(description="狭缝舞谱 · 从时序帧中抽取可追溯的时间切片")
    modes = parser.add_subparsers(dest="operation",required=True)
    performance = modes.add_parser("dance", help="从动作谱重演，存为循环 GIF")
    performance.add_argument("score",type=Path)
    performance.add_argument("output",type=Path, help="new .gif file")
    printer = modes.add_parser("scan",help="将 GIF 或自然排序的 PNG/JPEG 帧目录洗印成 PNG 与逐列坐标表")
    printer.add_argument("source",type=Path)
    printer.add_argument("score",type=Path)
    printer.add_argument("output",type=Path, help="new edition folder")
    verifier = modes.add_parser("verify", help="重新解码源帧并按保存配方逐项校对")
    verifier.add_argument("source", type=Path)
    verifier.add_argument("output", type=Path, help="existing edition folder")
    args = parser.parse_args()
    try:
        if args.operation == "verify":
            original = read_score(args.output/"recipe.json")
            with TemporaryDirectory() as tmp:
                score = Path(tmp)/"score.json"
                score.write_text(json.dumps(original["scan"]))
                copy = Path(tmp)/"replay"
                scan(args.source, score, copy)
                regenerated = read_score(copy/"recipe.json")
                verify_receipt(original, regenerated)
                for name in ("map.csv", "print.png"):
                    if (copy/name).read_bytes() != (args.output/name).read_bytes():
                        raise ValueError(f"replayed {name} differs from edition")
            print("Replayed source and verified print and map; receipt format", original["format"])
            return
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError(f"destination exists: {args.output}")
        if args.operation=="dance":
            dance(args.score,args.output)
        else:
            scan(args.source,args.score,args.output)
    except (OSError,ValueError,TypeError,KeyError,UnidentifiedImageError,Image.DecompressionBombError) as exc:
        parser.exit(2,f"slit-ballet: {exc}\n")
    print(args.output)

if __name__ == "__main__":
    main()
