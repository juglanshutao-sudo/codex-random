#!/usr/bin/env python3
"""Spillway command line."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import tempfile

from alloc import build
from ir import interpret
from machine import execute, pressure
from verify import verify


def asm(row):
    op, *args = row
    if op == "LD":
        return f"LD r{args[0]}, s{args[1]}"
    if op == "ST":
        return f"ST s{args[0]}, r{args[1]}"
    w, *rest = args
    operands = [f"r{v}" for v in rest]
    if op in ("ARG", "IMM"):
        operands[-1] = str(rest[-1])
    return f"{op}.i{w} " + ", ".join(operands)


def write_bundle(path, package):
    data = json.dumps(package, ensure_ascii=False, indent=2) + "\n"
    verify(json.loads(data))
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as out:
        temporary = out.name
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            os.unlink(temporary)
            raise
    try:
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def timeline(homes):
    changes = defaultdict(lambda: [[], []])
    for name, (start, end, kind, number) in homes.items():
        tag = f"{name}@{kind}{number}"
        changes[start][1].append(tag)
        changes[end][0].append(tag)
    print("\n point | releases | definitions | live count")
    live = 0
    for point, (released, defined) in sorted(changes.items()):
        live += len(defined) - len(released)
        print(f"{point:6} | {', '.join(released) or '-'} | {', '.join(defined) or '-'} | {live}")


def run(package, args, trace, show_timeline=False):
    block = verify(package)
    image = package["target"]
    source = interpret(block, args)
    target, events = execute(image, args, trace)
    if source != target:
        raise ValueError(f"differential mismatch: SSA={source}, target={target}")
    print(f"SSA {source}   TARGET {target}   SYMBOLIC OK")
    stats = pressure(image)
    print(f"K={image['registers']}  peak={stats['peak_registers']}  touched={stats['referenced_registers']}"
          f"  slots={image['slots']}  LD={stats['loads']}  ST={stats['stores']}  pc_count={stats['instructions']}")
    if show_timeline:
        timeline(package['homes'])
    if trace:
        offset = 0
        lines = package["source"].splitlines()
        for s, count in zip(block, package["groups"]):
            home = package["homes"].get(s.name)
            label = f"   [{home[0]},{home[1]}) -> {home[2]}{home[3]}" if home else ""
            print(f"\n{lines[s.line-1].strip()}{label}")
            for pc in range(offset, offset+count):
                print(f"  {pc:03} {asm(image['code'][pc]):24} reg={events[pc]['reg']} stack={events[pc]['stack']}")
            offset += count


def main(argv=None):
    cli = argparse.ArgumentParser(description="Typed SSA → finite-register machine")
    sub = cli.add_subparsers(dest="cmd", required=True)
    for name in ("compile", "demo", "run"):
        p = sub.add_parser(name)
        p.add_argument("path", type=Path)
        if name != "run":
            p.add_argument("--reuse-reloads", action="store_true", help="reuse valid scratch copies across groups")
            p.add_argument("-k", type=int, default=3, help="total physical registers, 2..32")
        if name == "compile":
            p.add_argument("-o", dest="output", type=Path, required=True)
        else:
            p.add_argument("--args", nargs="*", type=int, default=[])
            p.add_argument("--trace", action="store_true")
            p.add_argument("--timeline", action="store_true", help="show half-open interval events")
    args = cli.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
        if args.cmd == "run":
            run(json.loads(text), args.args, args.trace, args.timeline)
        else:
            package = build(text, args.k, args.reuse_reloads)
            if args.cmd == "demo":
                run(package, args.args, args.trace, args.timeline)
            else:
                if args.path.resolve() == args.output.resolve():
                    raise ValueError("source and destination must differ")
                write_bundle(args.output, package)
                print(f"exported {args.output} ({len(package['target']['code'])} target instructions)")
        return 0
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
