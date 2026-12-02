#!/usr/bin/env python3
"""Compile one ABC tune to a rehearsal bundle or verify a saved bundle."""
import argparse
from pathlib import Path
import sys
import tempfile
from engraving import svg_pages
from notation import parse_score, ScoreError
from performance import midi


def artifacts(score):
    yield "performance.mid", midi(score)
    for i,data in enumerate(svg_pages(score),1):
        yield f"sheet-{i:02d}.svg", data


def process(verb, source, destination):
    if source.stat().st_size > 256*1024:
        raise ScoreError("ABC input exceeds 256 KiB")
    score = parse_score(source.read_text(encoding="utf-8-sig"))
    if verb=="check":
        files = set()
        for name,data in artifacts(score):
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
            for name,data in artifacts(score):
                (stage/name).write_bytes(data)
            stage.rename(destination)
    print(f"{'Verified' if verb=='check' else 'Wrote'} {score.title} · {len(score.bars)} bars · {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="verb",required=True)
    for name,helptext in (("compile","write numbered A4 SVG pages and a MIDI performance"),
                          ("check","recompile in memory and compare the saved MIDI and every sheet")):
        cmd = sub.add_parser(name,help=helptext)
        cmd.add_argument("source",type=Path,help="UTF-8 ABC file containing one melody")
        cmd.add_argument("destination",type=Path,help="practice bundle directory")
    args = parser.parse_args()
    try:
        process(args.verb,args.source,args.destination)
    except (ScoreError,OSError,UnicodeError) as err:
        parser.exit(2, f"reed-atlas: {err}\n")


if __name__ == "__main__":
    main()
