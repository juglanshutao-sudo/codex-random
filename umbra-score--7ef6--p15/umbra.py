#!/usr/bin/env python3
"""Compile a paper shadow score into a self-contained SVG loop and contact sheet."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile

from project import compile_scene
from score import ScoreError, load_score
from svg import render_loop, render_sheet


@contextmanager
def export_lock(output: Path):
    marker = output / ".umbra-export.lock"
    try:
        marker.mkdir()
    except FileExistsError as error:
        raise ScoreError(f"output has an export lock at {marker}") from error
    try:
        yield
    finally:
        marker.rmdir()


def export(scene, output: Path, source: Path):
    assets = {"loop.svg": render_loop(scene), "contact.svg": render_sheet(scene)}
    destinations = {name: output / name for name in assets}
    if any(path.resolve() == source.resolve() for path in destinations.values()):
        raise ScoreError("an export would replace the source score; choose another output directory")
    output.mkdir(parents=True, exist_ok=True)
    with export_lock(output), tempfile.TemporaryDirectory(prefix=".umbra-", dir=output) as stage:
        for name, data in assets.items():
            destination = destinations[name]
            if destination.exists() and not destination.is_file():
                raise ScoreError(f"output path is not a writable file: {destination}")
            (Path(stage) / name).write_bytes(data)
        for name, destination in destinations.items():
            (Path(stage) / name).replace(destination)
    return tuple(destinations.values())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="check JSON and the complete depth timeline")
    validate.add_argument("score", type=Path, help="path to a UTF-8 JSON score")
    render = commands.add_parser("render", help="check and export the loop and contact sheet")
    render.add_argument("score", type=Path, help="path to a UTF-8 JSON score")
    render.add_argument("--out", type=Path, required=True, metavar="DIRECTORY",
                        help="write loop.svg and contact.svg to this directory")
    args = parser.parse_args(argv)
    try:
        scene = compile_scene(load_score(args.score))
        if args.command == "render":
            for path in export(scene, args.out, args.score):
                print(path)
        print(f"{scene.score.title} | {len(scene.score.occluders)} occluders | "
              f"{len(scene.times)} samples | {len(scene.score.frames)} contact frames")
        base, exported = scene.base_worst_error, scene.worst_error
        print(f"Projection bound {exported.pixels:.4g} px (tolerance {scene.score.tolerance_px:g} px), "
              f"{len(scene.times) - scene.base_samples} adaptive samples")
        if base.pixels > scene.score.tolerance_px:
            print(f"Base grid bound {base.pixels:.4g} px for {base.occluder!r} "
                  f"at {base.start:g}–{base.end:g}s")
    except (ScoreError, OSError) as error:
        print(f"umbra: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
