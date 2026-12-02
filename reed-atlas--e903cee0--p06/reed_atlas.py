#!/usr/bin/env python3
"""Compile one ABC tune to a rehearsal bundle or verify a saved bundle."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import tempfile
from engraving import svg_pages
from notation import parse_score, ScoreError
from performance import midi


def new_recipe(args, score, digest):
    match = re.fullmatch(r"([1-9][0-9]{0,5})(?:-([1-9][0-9]{0,5}))?", args.bars)
    if not match:
        raise ScoreError("use a 1-based bar number or inclusive range, e.g. --bars 2-4")
    return {"version":1, "source_sha256":digest, "first":int(match[1]),
            "last":int(match[2] or match[1]), "bpm":score.bpm if args.bpm is None else args.bpm,
            "passes":args.passes}


def apply_recipe(score, recipe, digest):
    fields = {"version","first","last","bpm","passes","source_sha256"}
    if not isinstance(recipe,dict) or set(recipe)!=fields:
        raise ScoreError("invalid practice recipe fields")
    if any(type(recipe[k]) is not int for k in fields-{"source_sha256"}) or recipe["version"]!=1:
        raise ScoreError("invalid practice recipe version or numeric fields")
    if recipe["source_sha256"]!=digest:
        raise ScoreError("source ABC differs from the practice recipe")
    first, last, bpm, passes = (recipe[k] for k in ("first","last","bpm","passes"))
    if not 1 <= first <= last <= len(score.bars):
        raise ScoreError(f"choose a bar range inside 1–{len(score.bars)}")
    if not 1 <= passes <= 12:
        raise ScoreError("choose 1–12 practice passes")
    if not 1 <= bpm <= 999 or not 1 <= round(60_000_000/(score.pulse*4*bpm)) <= 0xffffff:
        raise ScoreError("choose 1–999 bpm within the MIDI tempo range")
    return replace(score,bars=score.bars[first-1:last],first_bar=first,bpm=bpm,passes=passes,practice=True)


def artifacts(score, recipe):
    if recipe is not None:
        yield "practice.json", (json.dumps(recipe,indent=2,sort_keys=True)+"\n").encode()
    yield "performance.mid", midi(score)
    for i,data in enumerate(svg_pages(score),1):
        yield f"sheet-{i:02d}.svg", data


def process(args):
    source, destination = args.source, args.destination
    if source.stat().st_size > 256*1024:
        raise ScoreError("ABC input exceeds 256 KiB")
    raw = source.read_bytes()
    score = parse_score(raw.decode("utf-8-sig"))
    digest = hashlib.sha256(raw).hexdigest()
    recipe = None
    recipe_path = destination/"practice.json"
    if args.verb=="practice":
        recipe = new_recipe(args,score,digest)
    elif args.verb=="check" and recipe_path.exists():
        try:
            if recipe_path.stat().st_size>16384:
                raise ValueError("too large")
            recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
            if recipe is None:
                raise ValueError("empty")
        except (ValueError,RecursionError) as err:
            raise ScoreError("invalid saved practice recipe") from err
    if recipe is not None:
        score = apply_recipe(score,recipe,digest)
    if args.verb=="check":
        files = set()
        for name,data in artifacts(score,recipe):
            path = destination/name
            if not path.is_file() or path.read_bytes()!=data:
                raise ScoreError(f"{name} is missing or differs from this score")
            files.add(name)
        for path in destination.glob("sheet-*.svg"):
            if path.name not in files:
                raise ScoreError(f"unexpected extra sheet {path.name}")
    else:
        if destination.exists():
            raise ScoreError(f"destination already exists: {destination}; choose a new directory")
        destination.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent,prefix=".reed-atlas-") as scratch:
            stage = Path(scratch)/"finished"
            stage.mkdir()
            for name,data in artifacts(score,recipe):
                (stage/name).write_bytes(data)
            stage.rename(destination)
    print(f"{'Verified' if args.verb=='check' else 'Wrote'} {score.title} · {len(score.bars)} bars · {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="verb",required=True)
    for name,helptext in (("compile","write numbered A4 SVG pages and a MIDI performance"),
                          ("practice","print a bar range and repeat it in MIDI at a practice tempo"),
                          ("check","recompile in memory and compare the saved MIDI and every sheet")):
        cmd = sub.add_parser(name,help=helptext)
        cmd.add_argument("source",type=Path,help="UTF-8 ABC file containing one melody")
        cmd.add_argument("destination",type=Path,help="practice bundle directory")
        if name=="practice":
            cmd.add_argument("--bars",required=True,help="inclusive source bar numbers, e.g. 2-3 or 5")
            cmd.add_argument("--bpm",type=int,help="tempo of the original Q beat unit, e.g. a dotted quarter in 6/8")
            cmd.add_argument("--passes",type=int,default=1,help="1–12 consecutive performances of the range")
    args = parser.parse_args()
    try:
        process(args)
    except (ScoreError,OSError,UnicodeError) as err:
        parser.exit(2, f"reed-atlas: {err}\n")


if __name__ == "__main__":
    main()
