#!/usr/bin/env python3
"""Expand real terminfo capabilities or inspect a self-contained byte program."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile

from loom import Fault, MAX_PROGRAM, expand
from publish import publish


def unescape(text):
    buf = bytearray()
    ordinary = {"E": 27, "e": 27, "n": 10, "r": 13, "t": 9, "b": 8, "f": 12,
                "\\": 92, ",": 44, "s": 32}
    i = 0
    while i < len(text):
        if text[i] != "\\":
            buf.extend(text[i].encode("utf-8"))
            i += 1
            continue
        start = i
        i += 1
        if i < len(text) and text[i] in ordinary:
            buf.append(ordinary[text[i]])
            i += 1
        elif i < len(text) and text[i] == "x" and len(text[i + 1:i + 3]) == 2:
            try:
                buf.append(int(text[i + 1:i + 3], 16))
            except ValueError as exc:
                raise ValueError(f"bad hex escape at character {start}") from exc
            i += 3
        else:
            raise ValueError(f"unknown escape at character {start}")
    return bytes(buf)


def parameter(value):
    if value.startswith("s:"):
        return value[2:].encode()
    if value.startswith("hex:"):
        return bytes.fromhex(value[4:])
    return int(value.removeprefix("i:"), 10)


def source(args):
    if args.cap is not None:
        import curses
        try:
            curses.setupterm(args.term, 1)
        except curses.error as exc:
            raise ValueError(f"cannot load terminal {args.term!r}: {exc}") from exc
        program = curses.tigetstr(args.cap)
        if program is None:
            raise ValueError(f"string capability {args.cap!r} unavailable in {args.term!r}")
        return program
    if args.file is not None:
        with args.file.open("rb") as f:
            return f.read(MAX_PROGRAM + 1)
    return unescape(args.source)


def stage(path, stack):
    stream = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".loom-", delete=False)
    stack.callback(Path(stream.name).unlink, missing_ok=True)
    stack.callback(stream.close)
    return stream


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cap", help="terminal database string capability, such as setaf")
    group.add_argument("--source", help="program text, with \\E and \\xHH escapes")
    group.add_argument("--file", type=Path, help="read exact program bytes")
    parser.add_argument("--term", default="xterm-256color")
    parser.add_argument("--out", type=Path, help="save exact expanded bytes")
    parser.add_argument("--trace", type=Path, help="save instruction trace (JSON Lines)")
    parser.add_argument("--step", action="store_true", help="pause after each executed instruction")
    parser.add_argument("params", nargs="*", help="decimal numbers, s:UTF-8, or hex:raw")
    args = parser.parse_args(argv)
    try:
        paths = [p.resolve() for p in [args.file, args.out, args.trace] if p is not None]
        if len(paths) != len(set(paths)):
            raise ValueError("input, output and trace must use separate files")
        program = source(args)
        params = [parameter(s) for s in args.params]
        stepping = args.step
        with ExitStack() as resources:
            trace = stage(args.trace, resources) if args.trace else None

            def observe(event):
                nonlocal stepping
                line = json.dumps(event, separators=(",", ":"))
                if trace:
                    trace.write((line + "\n").encode())
                if stepping:
                    print(line, file=sys.stderr)
                    while True:
                        print("next [enter/n], continue [c], quit [q]> ", end="", file=sys.stderr, flush=True)
                        reply = sys.stdin.readline()
                        if not reply or reply.strip() == "q":
                            raise ValueError("stepping cancelled")
                        if reply.strip() in ("", "n", "c"):
                            stepping = reply.strip() != "c"
                            break

            data = expand(program, params, observe if trace or stepping else None)
            if args.out:
                raw = stage(args.out, resources)
                raw.write(data)
                raw.close()
            if trace:
                trace.close()
            files = []
            if args.out:
                files.append((raw.name, args.out))
            if trace:
                files.append((trace.name, args.trace))
            publish(files)
            print(data.hex())
    except (Fault, ValueError, OSError, ImportError) as exc:
        print(f"loom: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
