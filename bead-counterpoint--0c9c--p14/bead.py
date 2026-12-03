#!/usr/bin/env python3
"""Compose and audition reversible row-cycle variations."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from contour import ranked
from cycles import cycles
from phrase import event, note_name, pitch, replay
from sound import audio, midi


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def save(path, data):
    """Publish a complete new file without clobbering another session."""
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_bytes(data)
        os.link(temp, path)
    finally:
        temp.unlink()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd, desc in [
        ("pairs", "list pair cycles and candidate anchors"),
        ("suggest", "rank single trades by melodic travel in semitones"),
        ("show", "read the parts and pitches at a revision"),
        ("trade", "switch the orbit containing one symbol"),
        ("history", "print every changed beat, symbol and pitch"),
        ("rewind", "branch from any revision"),
        ("render", "export MIDI or PCM, with optional solo and A/B audio")]:
        arg = sub.add_parser(cmd, help=desc)
        arg.add_argument("source", type=Path, help="source score JSON")
        if cmd == "suggest":
            arg.add_argument("--goal", choices=("smooth", "angular"), default="smooth")
            arg.add_argument("--loop", action="store_true", help="include last-to-first intervals")
            arg.add_argument("--top", type=int, default=5, help="number of candidates to print")
        if cmd in ("pairs", "suggest"):
            arg.add_argument("--pair", type=int, nargs=2, metavar=("VOICE", "VOICE"))
        if cmd in ("show", "pairs", "suggest", "render"):
            arg.add_argument("--at", type=int, help="revision number (0 = original)")
        if cmd == "trade":
            arg.add_argument("first", type=int)
            arg.add_argument("second", type=int)
            arg.add_argument("anchor", help="any symbol in the desired orbit")
        if cmd == "rewind":
            arg.add_argument("revision", type=int)
        if cmd in ("rewind", "trade", "render"):
            arg.add_argument("output", type=Path, help="new output file")
        if cmd == "render":
            arg.add_argument("--solo", nargs="+", type=int, help="one or more voice numbers")
            arg.add_argument("--compare", type=int, metavar="A", help="play revision A then --at (WAV only)")
    return parser


def main():
    args = options().parse_args()
    score = json.loads(args.source.read_text(encoding="utf-8"), object_pairs_hook=unique)
    at = getattr(args, "at", None)
    grid = replay(score, at)
    revision = len(score["moves"]) if at is None else at
    n = len(grid)
    if args.action == "show":
        print(f"{score['title']}  /  revision {revision}  /  {score['bpm']} bpm")
        for i, row in enumerate(grid, 1):
            notes = [note_name(pitch(score, i, sym)) for sym in row]
            print(f"{i} {score['voices'][i-1]['name']:<16}  {' '.join(row):<22}  {' '.join(notes)}")
    elif args.action == "suggest":
        if args.top < 1:
            raise ValueError("--top must be positive")
        cost, choices = ranked(grid, score["palette"], args.pair, args.loop, args.goal == "angular")
        mode = "looped" if args.loop else "open"
        print(f"revision {revision} · {mode} phrase · {cost} semitones total · {len(choices)} trades")
        if not choices:
            print("No proper orbit in this selection.")
        for delta, a, b, anchor, beats in choices[:args.top]:
            print(f"  {cost + delta:>4} ({delta:+d})  trade {a} {b} {anchor}   beats {','.join(map(str, beats))}")
    elif args.action == "pairs":
        pairs = [args.pair] if args.pair else [(a, b) for a in range(1, n+1) for b in range(a+1, n+1)]
        for a, b in pairs:
            rings = cycles(grid, a, b)
            desc = " | ".join("→".join(ring + ring[:1]) for ring in rings)
            hint = "anchors " + ", ".join(r[0] for r in rings) if len(rings) > 1 else "whole phrase"
            print(f"{a}/{b}   {desc}   [{hint}]")
    elif args.action == "trade":
        changed, move = event(score, grid, args.first, args.second, args.anchor)
        score["moves"].append(move)
        assert replay(score) == changed
        save(args.output, json_bytes(score))
        print(f"revision {revision + 1} saved to {args.output}; beats {move['beats']}")
    elif args.action == "rewind":
        replay(score, args.revision)
        score["moves"] = score["moves"][:args.revision]
        save(args.output, json_bytes(score))
        print(f"revision {args.revision} saved to {args.output}")
    elif args.action == "history":
        old = score["matrix"]
        if not score["moves"]:
            print("revision 0 · original")
        for k, move in enumerate(score["moves"], 1):
            a, b = move["voices"]
            new, _ = event(score, old, a, b, move["anchor"])
            print(f"revision {k-1} → {k} · voices {a}/{b} · anchor {move['anchor']}")
            for col in move["beats"]:
                changes = []
                for part in (a, b):
                    u, v = old[part-1][col-1], new[part-1][col-1]
                    changes.append(f"{part} {u}/{note_name(pitch(score, part, u))} → {v}/{note_name(pitch(score, part, v))}")
                print(f"  beat {col}  " + "   ".join(changes))
            old = new
    else:
        parts = list(range(1, n + 1)) if args.solo is None else args.solo
        if any(x < 1 or x > n for x in parts) or len(parts) != len(set(parts)):
            raise ValueError("solo voices must be distinct and within the score")
        ext = args.output.suffix.lower()
        if ext in (".mid", ".midi") and args.compare is None:
            data = midi(score, grid, parts)
        elif ext == ".wav":
            sections = [grid] if args.compare is None else [replay(score, args.compare), grid]
            data, identical = audio(score, sections, parts)
            if identical:
                changed = [p for p in parts if sections[0][p-1] != grid[p-1]]
                if args.compare == revision:
                    detail = f"both takes use revision {revision}"
                elif not changed:
                    detail = "the selected voice lines are unchanged between these revisions"
                else:
                    choices = " or ".join(f"--solo {p}" for p in changed)
                    detail = f"the mix masks the changed lines; audition separately with {choices}"
                print(f"A/B samples are identical: {detail}.")
        else:
            raise ValueError("use .mid or .wav; --compare requires .wav")
        save(args.output, data)
        print(f"{args.output} · revision {revision} · voices {parts}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RecursionError) as exc:
        print(f"bead: {exc}", file=sys.stderr)
        sys.exit(2)
