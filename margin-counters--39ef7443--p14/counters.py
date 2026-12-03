#!/usr/bin/env python3
"""Replay, play and share a Napier counter board."""
import argparse
import itertools
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile

from board import Board, RuleError, bits, replay


def load(path):
    if path.stat().st_size > 4_000_000:
        raise RuleError("transcript exceeds 4 MB")

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise RuleError("duplicate JSON field")
        return obj

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def save(board, path):
    save_data(board.record(), path)


def save_data(data, path):
    if path is None:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    raw = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
    try:
        tmp.write_text(raw, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def summary(board):
    return (f"{board.a} × {board.b}  |  value={board.value()}  |  "
            f"{board.state()}  |  {len(board.steps)} moves  |  {len(board.live)} counters")


def show(board):
    print(summary(board))
    cells = board.buckets()
    columns = list(reversed(range(board.side)))
    print("      " + " ".join(f"{i:>3}" for i in columns) + "   i")
    for j in reversed(range(board.side)):
        row = [str(len(cells[i, j])) if cells[i, j] else "·" for i in columns]
        print(f"j={j:2}  " + " ".join(f"{q:>3}" for q in row) + ("   ◀ B" if j in bits(board.b) else ""))
    print("      " + " ".join("  ▲" if i in bits(board.a) else "   " for i in columns) + "   A")
    for (i, j), ids in sorted(board.buckets().items(), key=lambda kv: (sum(kv[0]), kv[0])):
        print(f"({i:2},{j:2})   {1 << (i+j):>6}  •  {' '.join(sorted(ids))}")


def tree(board, ident):
    if ident in board.origins:
        i, j = board.origins[ident]
        return f"{ident} [{1<<i} × {1<<j}]"
    if ident not in board.parents:
        raise RuleError(f"unknown counter {ident}")
    a, b = board.parents[ident]
    return f"{ident} ← ({tree(board, a)} + {tree(board, b)})"


def compare(left, right):
    if (left.a, left.b, left.side) != (right.a, right.b, right.side):
        raise RuleError("comparison requires the same ordered factors and board size")
    if any(b.state() != "canonical" for b in (left, right)):
        raise RuleError("comparison requires two completed canonical paths")
    a, b = left.origin_witness(), right.origin_witness()
    print("margin weights:", [1 << k for k in sorted(a)])
    print("canonical values:", left.value(), right.value())
    print("same moves:", left.steps == right.steps)
    print("same origin groups:", a == b)
    for k in sorted(a):
        if a[k] != b[k]:
            print(f"weight {1<<k}: {' + '.join(a[k])}  |  {' + '.join(b[k])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    def output(p):
        p.add_argument("-o", "--output", type=Path, help="write transcript (default: stdout)")
    def reading(name, help_text):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("log", type=Path)
        return p
    start = sub.add_parser("start", help="lay factors on the two margins")
    start.add_argument("a", type=int)
    start.add_argument("b", type=int)
    start.add_argument("--side", type=int, help="1..25; default fits inputs and full product")
    output(start)
    for command in ("show", "fork"):
        p = reading(command, "inspect or take a copy at a chosen step")
        p.add_argument("--at", type=int)
        if command == "fork":
            output(p)
    checks = reading("verify", "verify all moves and the recorded final claim")
    checks.add_argument("--complete", action="store_true")
    reading("ledger", "show every step, measured value, and resulting counter ID")
    legal = reading("moves", "list available manual moves, including reverse slides")
    legal.add_argument("--limit", type=int, default=20)
    for command in ("slide", "carry"):
        p = reading(command, "play one legal local move")
        p.add_argument("ids", nargs=1 if command == "slide" else 2)
        p.add_argument("x", type=int)
        p.add_argument("y", type=int)
        output(p)
    end = reading("finish", "continue the current position to its margin")
    choice = end.add_mutually_exclusive_group()
    choice.add_argument("--order", choices=("first", "last"), default="first")
    choice.add_argument("--seed", type=int)
    output(end)
    comp = reading("compare", "compare two verified paths on the same board")
    comp.add_argument("other", type=Path)
    witness = reading("tree", "show ancestors of any current or spent counter")
    witness.add_argument("id")
    reach = reading("reach", "can this original counter finish in a given margin weight?")
    reach.add_argument("origin", help="original ID, e.g. o0.1")
    reach.add_argument("weight", type=int, help="target power of two, e.g. 32")
    reach.add_argument("--budget", type=int, default=64, help="maximum marked weight levels to examine")
    reach.add_argument("--witness-only", action="store_true", help="export a directly replayable positive witness")
    output(reach)
    card = reading("card", "make a printable A4 board and cut-out counters")
    card.add_argument("directory", type=Path)
    card.add_argument("--pdf", action="store_true")
    args = parser.parse_args()
    if args.op == "start":
        if min(args.a, args.b) < 0 or max(args.a, args.b).bit_length() > 24:
            raise RuleError("factors must be nonnegative integers below 2^24")
        n = args.side
        if n is None:
            n = max(1, args.a.bit_length(), args.b.bit_length(),
                    ((args.a*args.b).bit_length()+2)//2)
        save(Board(args.a, args.b, n), args.output)
        return
    board = replay(load(args.log), getattr(args, "at", None))
    if args.op == "show":
        show(board)
    elif args.op == "fork":
        save(board, args.output)
    elif args.op == "verify":
        if args.complete and board.state() != "canonical":
            raise RuleError("expected a completed path; state is " + board.state())
        print(summary(board))
    elif args.op == "moves":
        if args.limit < 1:
            raise RuleError("limit must be positive")
        for move in itertools.islice(board.moves(), args.limit):
            print(json.dumps(move))
    elif args.op == "ledger":
        b = Board(board.a, board.b, board.side)
        print("step\tvalue\tresult\taction")
        print(f"0\t{b.value()}\t—\tsetup")
        for n, action in enumerate(board.steps, 1):
            b.apply(action)
            ident = action["slide"] if "slide" in action else f"m{len(b.parents)}"
            print(f"{n}\t{b.value()}\t{ident}\t{json.dumps(action, separators=(',', ':'))}")
    elif args.op in ("slide", "carry"):
        board.apply({args.op: args.ids[0] if args.op == "slide" else args.ids,
                     "to": [args.x, args.y]})
        save(board, args.output)
    elif args.op == "finish":
        board.finish(args.order, args.seed)
        save(board, args.output)
        if board.state() == "overflow":
            print("overflow: highest square retains its uncarried counters", file=sys.stderr)
    elif args.op == "tree":
        print(tree(board, args.id))
    elif args.op == "compare":
        compare(board, replay(load(args.other)))
    elif args.op == "reach":
        from reach import search
        result = search(board, args.origin, args.weight, args.budget)
        if args.witness_only and result["status"] != "reachable":
            raise RuleError(f"no witness exported: {result['status']} ({result['reason']})")
        save_data(result["witness"] if args.witness_only else result, args.output)
    elif args.op == "card":
        from paper import export
        export(board, args.directory, args.pdf)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError, subprocess.CalledProcessError) as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(2)
