"""Retrograde Room command line."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from room_audio import render
from room_export import write_midi, write_timeline
from room_score import compile_score, pitch_name, rational


def inspect(score):
    print(f"{score.title}   |   {score.meter[0]}/{score.meter[1]}   {score.tempo} quarter notes/min")
    print(f"{score.end} quarter beats   |   {score.ppq} ticks/quarter   |   {len(score.parts)} voices")
    for part in score.parts:
        v = part.voice
        inversion = f"  invert around {pitch_name(v.pivot)}" if v.pivot is not None else ""
        print(f"  {v.name:<12} entry {v.delay}  {v.order:<7}  length ×{v.scale}  "
              f"shift {v.transpose:+d}  {v.instrument}{inversion}  ends {part.events[-1].end}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compose, inspect and render exact-time canons.")
    actions = parser.add_subparsers(dest="action", required=True)
    show = actions.add_parser("inspect", help="validate the score and print each voice's timing")
    show.add_argument("score", type=Path)
    build = actions.add_parser("build", help="save a playable score bundle to a fresh folder")
    build.add_argument("score", type=Path)
    build.add_argument("-o", "--output", type=Path, required=True)
    build.add_argument("--no-audio", action="store_true", help="export exact MIDI and ledger without rendering a WAV")
    listen = actions.add_parser("audition", help="render selected voices or a passage to a new WAV file")
    listen.add_argument("score", type=Path)
    listen.add_argument("--voice", action="append", default=[], help="voice to hear (repeat for a duet)")
    listen.add_argument("--from-q", default="0", help="first quarter-beat position")
    listen.add_argument("--to-q", help="exclusive last quarter-beat position")
    listen.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        source = args.score.read_bytes()
        score = compile_score(source.decode("utf-8-sig"))
        inspect(score)
        if args.action == "audition":
            dest = args.output
            if dest.exists():
                raise ValueError(f"output already exists: {dest}; choose a new WAV file")
            first = rational(args.from_q, allow_zero=True)
            last = rational(args.to_q, allow_zero=True) if args.to_q is not None else None
            dest.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".retrograde-", dir=dest.parent) as tmp:
                preview = Path(tmp) / "preview.wav"
                render(score, preview, names=args.voice, from_q=first, to_q=last)
                # Publish only the finished artifact. Link creation refuses an existing destination.
                os.link(preview, dest)
            print(f"Saved {dest}")
        elif args.action == "build":
            dest = args.output
            if dest.exists():
                raise ValueError(f"output already exists: {dest}; choose a new folder")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".retrograde-", dir=dest.parent) as tmp:
                bundle = Path(tmp) / "bundle"
                bundle.mkdir()
                (bundle / "score.canon").write_bytes(source)
                write_midi(score, bundle / "voices.mid")
                if not args.no_audio:
                    render(score, bundle / "mix.wav")
                write_timeline(score, bundle / "timeline.tsv")
                bundle.rename(dest)
            print(f"Saved {dest}")
    except (OSError, ValueError) as error:
        print(f"retrograde-room: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
