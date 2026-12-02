#!/usr/bin/env python3
"""Inspect and replay pocket cube facelets from a fixed frame."""
import argparse
import json
from pathlib import Path
import sys

from corners import (CORNERS, FACES, SOLVED, InputIssue, decode, format_moves,
                     inverse, normalize, parse_moves)
import sticker_oracle


def read_input(path):
    if path is None:
        return SOLVED
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def replay(facelets, state, moves):
    # Compare the models at every primitive step, including inverse and half turns.
    for face, turns in moves:
        for _ in range(turns):
            state = state.quarter(face)
            facelets = sticker_oracle.quarter(facelets, face)
            if state.facelets() != facelets:
                raise RuntimeError(f"Internal verification failed while turning {face}.")
    return facelets, state


def report(facelets, state):
    if facelets != state.facelets():
        raise RuntimeError("Internal verification failed while reconstructing stickers.")
    parity = sum(a > b for i, a in enumerate(state.pieces) for b in state.pieces[i + 1:]) % 2
    return {
        "reachable": True, "facelets": state.facelets(),
        "corners": [{"slot": slot, "piece": CORNERS[piece], "twist": twist}
                    for slot, piece, twist in zip(CORNERS, state.pieces, state.twists)],
        "twist_sum": sum(state.twists), "permutation": ("even", "odd")[parity],
    }


def scan_candidates(facelets):
    """Try reorienting a single face photograph while its four neighbours stay put."""
    candidates = []
    for start in range(0, 24, 4):
        original = facelets[start:start + 4]
        grid = original
        for degrees in (90, 180, 270):
            grid = grid[2] + grid[0] + grid[3] + grid[1]
            if grid == original:
                continue
            candidate = facelets[:start] + grid + facelets[start + 4:]
            try:
                state = decode(candidate)
            except InputIssue:
                continue
            if state.facelets() != candidate:
                raise RuntimeError("Scan correction failed reconstruction.")
            candidates.append({"face": FACES[start // 4], "clockwise_degrees": degrees,
                               "facelets": candidate})
    return candidates


def render(data, output):
    if output == "json":
        print(json.dumps(data, indent=2))
        return
    if "error" in data:
        print(f"{data['error']} | {data['message']}", file=sys.stderr)
        print(json.dumps(data["witness"], ensure_ascii=False), file=sys.stderr)
        if "scan_candidates" in data:
            candidates = data["scan_candidates"]
            print(f"{len(candidates)} possible single-grid reorientations.", file=sys.stderr)
            for item in candidates:
                print(f"  {item['face']} {item['clockwise_degrees']}° clockwise  {item['facelets']}",
                      file=sys.stderr)
        return
    if output == "facelets":
        print(data["facelets"])
        return
    print("REACHABLE  |  twist sum", data["twist_sum"], "|", data["permutation"], "permutation")
    print("Stickers   ", " ".join(data["facelets"][i:i+4] for i in range(0, 24, 4)))
    print("Slot       ", "  ".join(row["slot"] for row in data["corners"]))
    print("Piece      ", "  ".join(row["piece"] for row in data["corners"]))
    print("Twist      ", "  ".join(f"{row['twist']:3d}" for row in data["corners"]))
    if "moves" in data:
        print("Applied    ", data["moves"] or "(empty)")
        print("Undo       ", data["inverse"] or "(empty)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    inspect = commands.add_parser("inspect", help="Validate a facelet file (default: stdin)")
    inspect.add_argument("file", nargs="?", default="-", help="24 URFDLB stickers; use - for stdin")
    inspect.add_argument("--check-scan", action="store_true",
                         help="On an invalid scan, try rotating each single 2×2 input grid")
    turn = commands.add_parser("turn", help="Apply a sequence and calculate its inverse")
    turn.add_argument("sequence", help="For example: R U2 F'")
    turn.add_argument("--from", dest="file", metavar="FILE", help="Initial state (default: solved)")
    turn.add_argument("--undo", action="store_true", help="Apply inverse of the supplied sequence")
    for sub in (inspect, turn):
        sub.add_argument("--format", choices=("text", "json", "facelets"), default="text")
    args = parser.parse_args(argv)
    try:
        facelets = normalize(read_input(args.file))
        state = decode(facelets)
        moves = []
        if args.cmd == "turn":
            moves = parse_moves(args.sequence)
            if args.undo:
                moves = inverse(moves)
            facelets, state = replay(facelets, state, moves)
        data = report(facelets, state)
        if args.cmd == "turn":
            data.update(moves=format_moves(moves), inverse=format_moves(inverse(moves)))
    except InputIssue as issue:
        data = {"error": issue.code, "message": str(issue), "witness": issue.witness}
        if issue.code != "notation":
            data["reachable"] = False
        if getattr(args, "check_scan", False) and issue.code not in ("length", "symbol"):
            data["scan_candidates"] = scan_candidates(facelets)
        render(data, args.format)
        return 2 if issue.code == "notation" else 1
    except (OSError, UnicodeError) as issue:
        render({"error": "file", "message": str(issue), "witness": {}}, args.format)
        return 2
    render(data, args.format)
    return 0


if __name__ == "__main__":
    sys.exit(main())
