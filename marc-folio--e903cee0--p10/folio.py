#!/usr/bin/env python3
"""Inspect, decode and reconstruct UTF-8 MARC21 records."""
import argparse
from contextlib import contextmanager
import json
import mmap
import os
from pathlib import Path
import shutil
import sys
import tempfile

from marc import encode_record, identify_byte, scan


def json_line(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


@contextmanager
def source_file(source):
    if source == "-":
        yield sys.stdin.buffer
    else:
        with open(source, "rb") as handle:
            yield handle


@contextmanager
def mapped(source):
    # Regular input stays on disk; pipes need a seekable backing for byte recovery.
    with source_file(source) as inp:
        if not inp.seekable():
            with tempfile.TemporaryFile() as backing:
                shutil.copyfileobj(inp, backing)
                backing.flush()
                with read_map(backing) as data:
                    yield data
        else:
            with read_map(inp) as data:
                yield data


@contextmanager
def read_map(handle):
    if os.fstat(handle.fileno()).st_size:
        with mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
            yield data
    else:
        yield b""


@contextmanager
def destination(path):
    """Publish to a named path by atomic rename or copy staged output to stdout."""
    parent = None if path == "-" else Path(path).parent
    with tempfile.NamedTemporaryFile(dir=parent, delete=False) as staged:
        name = staged.name
        try:
            yield staged
            staged.flush()
            if path == "-":
                staged.seek(0)
                shutil.copyfileobj(staged, sys.stdout.buffer)
                sys.stdout.buffer.flush()
            else:
                staged.close()
                os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)


class InvalidBatch(Exception):
    pass


def emit(obj):
    sys.stderr.buffer.write(json_line(obj))


def decode(args):
    damage = False
    with destination(args.output) as out, mapped(args.input) as data:
        for record, view in scan(data):
            if record is None:
                emit(view)
                damage = True
            else:
                out.write(json_line(record))
        if damage and not args.salvage:
            raise InvalidBatch
    return int(damage)


def encode(args):
    with destination(args.output) as out, source_file(args.input) as inp:
        for line_no, line in enumerate(inp, 1):
            try:
                record = json.loads(line.decode("utf-8"), object_pairs_hook=unique_keys)
                out.write(encode_record(record))
            except (ValueError, RecursionError) as exc:
                emit(dict(status="invalid_json_record", line=line_no, message=str(exc)))
                raise InvalidBatch from None
    return 0


def inspect(args):
    damage = False
    with mapped(args.input) as data:
        for _, view in scan(data):
            damage |= view["status"] == "damaged"
            sys.stdout.buffer.write(json_line(view))
    return int(damage)


def locate(args):
    with mapped(args.input) as data:
        if not 0 <= args.offset < len(data):
            emit(dict(status="offset_outside_input", offset=args.offset, size=len(data)))
            return 1
        for _, view in scan(data):
            if view["start"] <= args.offset < view["end"]:
                sys.stdout.buffer.write(json_line(identify_byte(data, view, args.offset)))
                return int(view["status"] == "damaged")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for name, help_text, handler in [
        ("inspect", "write absolute byte layouts and damaged spans as JSONL", inspect),
        ("decode", "convert ISO 2709 bytes to editable JSONL", decode),
        ("encode", "rebuild an ISO 2709 stream from JSONL", encode),
    ]:
        sub = actions.add_parser(name, help=help_text)
        sub.add_argument("input", help="input file, or - for stdin")
        if name != "inspect":
            sub.add_argument("output", help="destination file, or - for stdout")
        if name == "decode":
            sub.add_argument("--salvage", action="store_true", help="publish intact records even if damage is present")
        sub.set_defaults(handler=handler)
    location = actions.add_parser("locate", help="identify the field and component containing an absolute byte offset")
    location.add_argument("input", help="input file, or - for stdin")
    location.add_argument("offset", type=int, help="zero-based absolute byte offset")
    location.set_defaults(handler=locate)
    args = parser.parse_args(argv)
    try:
        dest = getattr(args, "output", "-")
        if args.input != "-" and dest != "-" and os.path.exists(dest) and os.path.samefile(args.input, dest):
            raise OSError("input and output refer to the same file")
        return args.handler(args)
    except InvalidBatch:
        return 1
    except OSError as exc:
        emit(dict(status="io_error", message=str(exc)))
        return 2


if __name__ == "__main__":
    sys.exit(main())
