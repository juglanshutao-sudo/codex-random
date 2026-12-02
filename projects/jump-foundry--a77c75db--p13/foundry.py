#!/usr/bin/env python3
"""Inspect how instruction widths change the addresses of a small program."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
import tempfile

from assembler import assemble
from machine import decode, execute


def explain(image):
    lines = [f"source line {ins.line}: {ins.name}" for ins in image.instructions]
    for stage in image.rounds:
        print(f"round {stage.number} | {stage.byte_count} bytes")
        for b in stage.branches:
            action = "widen" if b["line"] in stage.promoted else "keep"
            print(f"  line {b['line']:>3}  pc {b['pc']:>5}  width {b['width']}  "
                  f"target {b['label']}@{b['target']}  delta {b['delta']:+d}  {action}")
        print("  symbols", json.dumps(stage.symbols, ensure_ascii=False))
    print("line addresses across rounds")
    for i, label in enumerate(lines):
        print(f"  {label:<23}", " -> ".join(str(r.pcs[i]) for r in image.rounds))


def write_binary(destination, data):
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(tmp, destination)
        finally:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    asm = commands.add_parser("asm", help="assemble a UTF-8 source file")
    asm.add_argument("-o", "--output", type=Path, required=True)
    exp = commands.add_parser("explain", help="show each proposed layout and its decisions")
    exp.add_argument("--json", action="store_true")
    for cmd in (asm, exp):
        cmd.add_argument("source", type=Path)
        cmd.add_argument("--all-long", action="store_true", help="force every branch to 3 bytes")
    dis = commands.add_parser("dis", help="decode and validate a raw bytecode file")
    run = commands.add_parser("run", help="execute a validated bytecode file")
    for cmd in (dis, run):
        cmd.add_argument("image", type=Path)
    run.add_argument("--limit", type=int, default=10000)
    run.add_argument("--trace", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command in ("asm", "explain"):
            image = assemble(args.source.read_text(encoding="utf-8"), args.all_long)
            if args.command == "asm":
                if args.output.exists() and args.output.samefile(args.source):
                    raise ValueError("output would overwrite the source file")
                write_binary(args.output, image.code)
                print(f"{len(image.code)} bytes, {len(image.rounds)} layout round(s)")
            elif args.json:
                print(json.dumps({"instructions": [asdict(i) for i in image.instructions],
                                  "rounds": [asdict(r) for r in image.rounds]}, indent=2))
            else:
                explain(image)
        else:
            with args.image.open("rb") as stream:
                data = stream.read(65537)
            if args.command == "dis":
                for ins in decode(data):
                    raw = data[ins.pc:ins.pc + ins.size].hex(" ")
                    operand = "" if ins.operand is None else f"{ins.operand:+d}"
                    target = "" if ins.target is None else f" -> {ins.target:04x}"
                    print(f"{ins.pc:04x}  {raw:<8}  {ins.name:<4} {operand}{target}".rstrip())
            else:
                result = asdict(execute(data, args.limit, trace=args.trace))
                if not args.trace:
                    del result["trace"]
                print(json.dumps(result))
    except (ValueError, OSError) as exc:
        print(f"foundry: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
