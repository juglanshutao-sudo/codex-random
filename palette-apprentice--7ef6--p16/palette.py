#!/usr/bin/env python3
"""Fit, edit and apply a reference color codebook."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import numpy as np
from PIL import Image, ImageOps

from engine import ALGORITHM, LAB_ALGORITHM, LAB_SCALE, LAB_SCHEMA
from engine import MAX_ITERATIONS, MAX_PIXELS, RESTARTS, SCHEMA
from engine import attempt_rank, fit, image_digest, map_rgb, metrics, uniform_grid


def decode(path):
    with Image.open(path) as original:
        if original.width * original.height > MAX_PIXELS:
            raise ValueError(f"{path}: image exceeds {MAX_PIXELS:,} pixels")
        if getattr(original, "n_frames", 1) != 1:
            raise ValueError(f"{path}: provide one still image")
        if original.mode not in {"RGB", "RGBA", "L", "LA", "P", "1"}:
            raise ValueError(f"{path}: convert to an opaque 8-bit sRGB image")
        image = ImageOps.exif_transpose(original)
        if "A" in image.getbands() or "transparency" in image.info:
            if image.convert("RGBA").getchannel("A").getextrema() != (255, 255):
                raise ValueError(f"{path}: flatten transparency before use")
        return np.asarray(image.convert("RGB"))


def hex_color(value):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"{value!r}: expected #RRGGBB")
    return [int(value[offset:offset + 2], 16) for offset in (1, 3, 5)]


def hex_string(color):
    return "#{:02X}{:02X}{:02X}".format(*color)


def exact_keys(obj, keys):
    return isinstance(obj, dict) and set(obj) == set(keys.split())


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def distance_of(model):
    return model.get("distance", "rgb")


def model_check(model):
    if not isinstance(model, dict):
        raise ValueError("model must be a JSON object")
    schema = model.get("schema_version")
    is_lab = schema == LAB_SCHEMA
    fields = "schema_version space budget seed swatches training"
    if (not exact_keys(model, fields + (" distance" if is_lab else ""))
            or type(schema) is not int or schema not in (SCHEMA, LAB_SCHEMA)
            or (is_lab and model["distance"] != "lab")
            or model["space"] != "sRGB8"
            or not integer(model["budget"], 1, 256)
            or not integer(model["seed"], 0, 2**64 - 1)
            or not isinstance(model["swatches"], list)
            or not 1 <= len(model["swatches"]) <= model["budget"]):
        raise ValueError("invalid model header, budget, seed or swatch count")
    seen = set()
    for entry in model["swatches"]:
        if (not exact_keys(entry, "rgb locked") or type(entry["locked"]) is not bool
                or not isinstance(entry["rgb"], list) or len(entry["rgb"]) != 3
                or not all(integer(channel, 0, 255) for channel in entry["rgb"])):
            raise ValueError("invalid model swatch, expected RGB8 triplet and boolean locked")
        color = tuple(entry["rgb"])
        if color in seen:
            raise ValueError(f"duplicate model swatch {hex_string(color)}")
        seen.add(color)
    training = model["training"]
    if training is None:
        return
    lock_count = sum(entry["locked"] for entry in model["swatches"])
    if not all(entry["locked"] for entry in model["swatches"][:lock_count]):
        raise ValueError("fitted models must list locked swatches first")
    if (not exact_keys(training, "algorithm image_sha256 size source_colors sse winning_attempt attempts")
            or training["algorithm"] != (LAB_ALGORITHM if is_lab else ALGORITHM)
            or not isinstance(training["image_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", training["image_sha256"])
            or not isinstance(training["size"], list) or len(training["size"]) != 2
            or not all(integer(side, 1, MAX_PIXELS) for side in training["size"])
            or not isinstance(training["attempts"], list)
            or not 1 <= len(training["attempts"]) <= RESTARTS
            or not integer(training["winning_attempt"], 1, len(training["attempts"]))):
        raise ValueError("invalid training provenance; use edit to modify swatches")
    pixels = training["size"][0] * training["size"][1]
    if pixels > MAX_PIXELS or not integer(training["source_colors"], 1, min(pixels, 2**24)):
        raise ValueError("invalid training dimensions or source color count")
    max_pixel_sse = (400 * LAB_SCALE) ** 2 if is_lab else 3 * 255**2
    for item in training["attempts"]:
        if (not exact_keys(item, "sse iterations converged codebook_size")
                or not integer(item["sse"], 0, pixels * max_pixel_sse)
                or not integer(item["iterations"], 1, MAX_ITERATIONS)
                or type(item["converged"]) is not bool
                or (not item["converged"] and item["iterations"] != MAX_ITERATIONS)
                or not integer(
                    item["codebook_size"], max(1, lock_count),
                    min(model["budget"], lock_count + training["source_colors"]),
                )):
            raise ValueError("invalid fit attempt")
    attempts = training["attempts"]
    if (any(item["sse"] == 0 for item in attempts[:-1])
            or (lock_count == model["budget"] and (
                len(attempts) != 1 or attempts[0]["iterations"] != 1
                or not attempts[0]["converged"]
            ))
            or (lock_count < model["budget"] and attempts[-1]["sse"] > 0
                and len(attempts) != RESTARTS)):
        raise ValueError("invalid fit attempt sequence")
    winner_index, winner = min(enumerate(attempts), key=lambda pair: attempt_rank(pair[1], pair[0]))
    if training["winning_attempt"] != winner_index + 1:
        raise ValueError("declared winner disagrees with attempt ranking")
    if (type(training["sse"]) is not int or winner["sse"] != training["sse"]
            or winner["codebook_size"] != len(model["swatches"])):
        raise ValueError("training summary and saved swatches disagree")


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key in model")
    return data


def load_model(path):
    if path.stat().st_size > 262_144:
        raise ValueError("model exceeds 256 KiB")
    model = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    model_check(model)
    return model


def distinct_paths(output, *inputs):
    for input_path in inputs:
        if output.resolve() == input_path.resolve() or (
            output.exists() and input_path.exists() and output.samefile(input_path)
        ):
            raise ValueError(f"output {output} aliases an input")


def output_file(path, write):
    """Replace a complete file atomically within the destination directory."""
    if not path.parent.is_dir():
        raise ValueError(f"create output parent directory first: {path.parent}")
    if path.is_symlink():
        raise ValueError(f"output file cannot be a symlink: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        write(temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, payload):
    output_file(path, lambda temp: temp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8"))


def save_model(path, model):
    model_check(model)
    write_json(path, model)


def palette_of(model):
    return [entry["rgb"] for entry in model["swatches"]]


def png(path, indices, codebook):
    indexed = Image.fromarray(indices)
    indexed.putpalette(np.asarray(codebook, dtype=np.uint8).tobytes())
    output_file(path, lambda temp: indexed.save(temp, format="PNG"))


def train(args):
    distinct_paths(args.out, args.reference)
    chosen = fit(
        decode(args.reference), args.budget, [hex_color(x) for x in args.lock],
        args.seed, args.distance,
    )
    save_model(args.out, chosen)
    describe(chosen)


def describe(model):
    print(f"{len(model['swatches'])}/{model['budget']} swatches · seed {model['seed']}")
    is_lab = distance_of(model) == "lab"
    if is_lab:
        print("Lab ΔE76 assignment · source-color medoids")
    for number, entry in enumerate(model["swatches"], start=1):
        state = "locked" if entry["locked"] else "free"
        print(f"  {number:3}  {hex_string(entry['rgb'])}  {state}")
    training = model["training"]
    if training is None:
        print("Edited codebook · no current fit statistics")
    else:
        loss = f"Lab SSE (×{LAB_SCALE}²)" if is_lab else "RGB SSE"
        print(f"Reference {loss} {training['sse']:,} · attempt {training['winning_attempt']}")


def inspect(args):
    describe(load_model(args.model))


def require_slot(model, slot):
    if not 1 <= slot <= len(model["swatches"]):
        raise ValueError(f"slot {slot} outside 1–{len(model['swatches'])}")
    return model["swatches"][slot - 1]


def update_locks(model, args):
    if set(args.lock_slot) & set(args.unlock_slot):
        raise ValueError("cannot lock and unlock the same slot")
    for slot in args.lock_slot:
        require_slot(model, slot)["locked"] = True
    for slot in args.unlock_slot:
        require_slot(model, slot)["locked"] = False


def edit(args):
    distinct_paths(args.out, args.model)
    model = load_model(args.model)
    if not (args.set or args.lock_slot or args.unlock_slot):
        raise ValueError("provide a color edit or lock change")
    seen = set()
    for setting in args.set:
        match = re.fullmatch(r"([0-9]{1,3}):(#[0-9a-fA-F]{6})", setting)
        if not match:
            raise ValueError(f"{setting!r}: expected SLOT:#RRGGBB")
        slot = int(match[1])
        if slot in seen:
            raise ValueError(f"multiple edits for slot {slot}")
        seen.add(slot)
        require_slot(model, slot)["rgb"] = hex_color(match[2])
    update_locks(model, args)
    model["training"] = None
    save_model(args.out, model)
    describe(model)


def refit(args):
    distinct_paths(args.out, args.model, args.reference)
    model = load_model(args.model)
    update_locks(model, args)
    locked = [entry["rgb"] for entry in model["swatches"] if entry["locked"]]
    locked.extend(hex_color(x) for x in args.lock)
    chosen = fit(
        decode(args.reference),
        model["budget"] if args.budget is None else args.budget,
        locked,
        model["seed"] if args.seed is None else args.seed,
        distance_of(model) if args.distance is None else args.distance,
    )
    save_model(args.out, chosen)
    describe(chosen)


def apply(args):
    distinct_paths(args.out, args.model, args.target)
    model = load_model(args.model)
    codebook = palette_of(model)
    _, indices = map_rgb(decode(args.target), codebook, distance_of(model))
    png(args.out, indices, codebook)
    print(f"Indexed PNG → {args.out}")


def median_cut(rgb, budget):
    adaptive = Image.fromarray(rgb).quantize(
        colors=budget, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    palette = adaptive.getpalette()
    indices = sorted(index for _, index in adaptive.getcolors(maxcolors=256))
    return list(dict.fromkeys(tuple(palette[3 * i:3 * i + 3]) for i in indices))


def compare(args):
    model = load_model(args.model)
    distance = distance_of(model)
    rgb = decode(args.target)
    codebooks = {
        "transfer": palette_of(model),
        "fixed_rgb_grid": uniform_grid(model["budget"]),
        "pillow_median_cut": median_cut(rgb, model["budget"]),
    }
    results = {}
    filenames = [args.out / f"{method}.png" for method in codebooks]
    filenames.append(args.out / "report.json")
    for path in filenames:
        distinct_paths(path, args.model, args.target)
        if path.is_symlink() or path.is_dir():
            raise ValueError(f"invalid comparison output: {path}")
    args.out.mkdir(parents=True, exist_ok=True)
    for method, centers in codebooks.items():
        mapped, indices = map_rgb(rgb, centers, distance)
        out = args.out / f"{method}.png"
        png(out, indices, centers)
        results[method] = {
            **metrics(rgb, mapped),
            "file": out.name,
            "codebook_size": len(centers),
            "used_colors": len(np.unique(indices)),
            "swatches": [hex_string(color) for color in centers],
        }
    training = model["training"]
    target_hash = image_digest(rgb)
    same_as_reference = None if training is None else target_hash == training["image_sha256"]
    distance_label = "Lab ΔE76 (fixed-point)" if distance == "lab" else "sRGB8"
    write_json(args.out / "report.json", {
        "budget": model["budget"],
        "target_size": [rgb.shape[1], rgb.shape[0]],
        "target_sha256": target_hash,
        "target_is_reference": same_as_reference,
        "assignment": f"nearest squared {distance_label} distance, first swatch wins ties",
        "results": results,
    })
    print(f"{'method':<20} {'RGB RMSE':>10} {'mean ΔE76':>10} {'used':>6}")
    for method, result in results.items():
        print(f"{method:<20} {result['rgb_rmse']:>10.3f} {result['delta_e76_mean']:>10.3f} {result['used_colors']:>6}")
    if same_as_reference:
        print("Target pixels match the training image; this is an in-sample comparison.")


def parser():
    root = argparse.ArgumentParser(
        description="Learn a lockable palette from one image, then map another to indexed PNG."
    )
    commands = root.add_subparsers(required=True)
    definitions = (
        (train, "train", "learn a palette and write model JSON", ("reference",)),
        (inspect, "inspect", "show an existing model's numbered swatches", ("model",)),
        (edit, "edit", "change saved swatches or lock flags", ("model",)),
        (refit, "refit", "fit again using saved locks and settings", ("reference", "model")),
        (apply, "apply", "remap an image to an indexed PNG", ("model", "target")),
        (compare, "compare", "write mapped images and baseline distortion report", ("model", "target")),
    )
    for handler, name, summary, positions in definitions:
        sub = commands.add_parser(name, help=summary, description=summary)
        sub.set_defaults(handler=handler)
        for argument in positions:
            sub.add_argument(argument, type=Path)
        if name != "inspect":
            sub.add_argument("-o", "--out", type=Path, required=True,
                             help="output directory" if name == "compare" else "output file")
        if name in {"train", "refit"}:
            sub.add_argument("-k", "--budget", type=int, required=name == "train", help="swatch budget (1–256)")
            sub.add_argument("--seed", type=int, default=16 if name == "train" else None,
                             help="unsigned 64-bit random seed")
            sub.add_argument("--distance", choices=("rgb", "lab"), default="rgb" if name == "train" else None,
                             help="fit and assign in sRGB8 or CIELAB (default: rgb on train, inherit on refit)")
            sub.add_argument("--lock", action="append", default=[], metavar="#RRGGBB",
                             help="keep this exact swatch (repeatable)")
        if name in {"edit", "refit"}:
            sub.add_argument("--lock-slot", action="append", default=[], type=int, metavar="N",
                             help="lock an existing one-based slot (repeatable)")
            sub.add_argument("--unlock-slot", action="append", default=[], type=int, metavar="N",
                             help="unlock an existing one-based slot (repeatable)")
        if name == "edit":
            sub.add_argument("--set", action="append", default=[], metavar="N:#RRGGBB",
                             help="replace a one-based slot (repeatable)")
    return root


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        args.handler(args)
    except (OSError, ValueError, RecursionError, Image.DecompressionBombError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
