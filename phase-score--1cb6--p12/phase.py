#!/usr/bin/env python3
"""Phase Score: compose, inspect and audition finite polymetric scores."""
import argparse
import json
from pathlib import Path
import tempfile

from score import compile_score, grid, load, validate


def publish(score, notes, dest, rate):
    from render import write_csv, write_midi, write_wav
    dest = Path(dest)
    if dest.exists():
        raise ValueError(f"output already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp)/"bundle"
        staged.mkdir()
        write_midi(staged/"score.mid", score, notes)
        write_wav(staged/"audition.wav", score, notes, rate)
        write_csv(staged/"events.csv", score, notes)
        staged.rename(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="print the shared step grid")
    show.add_argument("score")
    show.add_argument("--start", type=int, default=0)
    show.add_argument("--count", type=int, default=32)
    render = commands.add_parser("render", help="export named MIDI tracks, stereo WAV and event CSV")
    render.add_argument("score")
    render.add_argument("output", help="new output directory")
    render.add_argument("--rate", type=int, choices=[32000, 44100, 48000], default=32000)
    edit = commands.add_parser("rotate", help="save a score copy with one voice shifted by a step delta")
    edit.add_argument("score")
    edit.add_argument("voice")
    edit.add_argument("delta", type=int)
    edit.add_argument("output", help="new JSON score")
    compare = commands.add_parser("compare", help="audition a shared step window as A, one beat silence, then B")
    compare.add_argument("score", metavar="A")
    compare.add_argument("other", metavar="B")
    compare.add_argument("output", help="new A/B output directory")
    compare.add_argument("--start", type=int, default=0)
    compare.add_argument("--count", type=int, default=16)
    compare.add_argument("--solo", metavar="VOICE")
    compare.add_argument("--rate", type=int, choices=[32000, 44100, 48000], default=32000)
    args = parser.parse_args()
    try:
        s = load(args.score)
        if args.command == "rotate":
            v = next((v for v in s["voices"] if v["name"] == args.voice), None)
            if v is None:
                raise ValueError(f"unknown voice {args.voice!r}")
            v["rotation"] = (v["rotation"] + args.delta) % v["steps"]
            validate(s)
            with open(args.output, "x", encoding="utf-8") as out:
                json.dump(s, out, ensure_ascii=False, indent=2)
                out.write("\n")
            print(f"{v['name']} rotation = {v['rotation']} → {args.output}")
        elif args.command == "compare":
            from compare import write_pair
            write_pair(s, load(args.other), args.output, args.start, args.count, args.solo, args.rate)
            print(f"A → one beat of silence → B: {args.output}")
        elif args.command == "show":
            grid(s, compile_score(s), args.start, args.count)
        else:
            notes = compile_score(s)
            publish(s, notes, args.output, args.rate)
            print(f"{len(notes)} notes / {len(s['voices'])} voices → {args.output}")
    except (ValueError, OSError) as error:
        parser.exit(2, f"phase: {error}\n")


if __name__ == "__main__":
    main()
