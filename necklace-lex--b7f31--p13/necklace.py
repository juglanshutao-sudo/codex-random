#!/usr/bin/env python3
"""Classify circular words and validate portable Lyndon certificates."""
import argparse
from contextlib import ExitStack
from itertools import zip_longest
import json
import sys
from certificate import Invalid, SCHEMA, record, require, verify
from words import factor_runs, least_shift, root_length


def issue(source, word):
    shift = least_shift(word)
    period = root_length(word)
    return {"schema": SCHEMA, "source": source, "representative": word[shift:] + word[:shift],
            "left_shift": shift, "period": period, "exponent": len(word) // period if period else 0,
            "orbit_size": period or 1, "primitive_root": word[:period], "factor_runs": factor_runs(word)}


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, f"duplicate JSON key {key!r}")
        value[key] = item
    return value


def read_lines(stream, label):
    for line_no, raw in enumerate(stream, 1):
        try:
            obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        except (ValueError, RecursionError) as exc:
            raise Invalid(f"{label}:{line_no}: {exc}") from None
        yield line_no, obj


def input_words(stream, label):
    for line, source in read_lines(stream, label):
        try:
            word = record(source)
        except (ValueError, RecursionError) as exc:
            raise Invalid(f"{label}:{line}: {exc}") from None
        yield line, source, word


def emit(value):
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    sys.stdout.buffer.write(raw.encode("utf-8") + b"\n")


def groups(rows):
    classes = {}
    for line, source, word in rows:
        shift = least_shift(word)
        key = tuple(word[shift:] + word[:shift])
        if key not in classes:
            classes[key] = {"representative": list(key), "period": root_length(word), "members": []}
        classes[key]["members"].append({"line": line, "id": source["id"], "left_shift": shift})
    for entry in classes.values():
        emit(entry)


def verify_stream(stream, label, originals):
    certificates = read_lines(stream, label)
    count = 0
    if originals is None:
        pairs = ((row, None) for row in certificates)
    else:
        pairs = zip_longest(certificates, originals)
    for row, original in pairs:
        require(row is not None, f"{label}: missing certificate at row {count + 1}")
        line, cert = row
        try:
            verify(cert)
            if originals is not None:
                require(original is not None and original[1] == cert["source"],
                        "certificate differs from original input row")
        except (ValueError, RecursionError) as exc:
            raise Invalid(f"{label}:{line}: {exc}") from None
        count += 1
    emit({"verified": count, "source_checked": originals is not None})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("analyze", "issue one certificate per record"),
                            ("group", "collect observations by exact rotation class"),
                            ("verify", "validate certificates and optionally bind to original input")):
        part = commands.add_parser(name, help=help_text)
        part.add_argument("file", nargs="?", default="-", help="UTF-8 JSONL path or - for stdin")
        if name == "verify":
            part.add_argument("--source", help="original input JSONL, checked row for row")
    args = parser.parse_args()
    try:
        with ExitStack() as stack:
            def open_input(path):
                return sys.stdin.buffer if path == "-" else stack.enter_context(open(path, "rb"))

            stream = open_input(args.file)
            if args.command == "verify":
                originals = None
                if args.source is not None:
                    require((args.source, args.file) != ("-", "-"), "only one input may use stdin")
                    originals = input_words(open_input(args.source), args.source)
                verify_stream(stream, args.file, originals)
            elif args.command == "group":
                groups(input_words(stream, args.file))
            else:
                for _, source, word in input_words(stream, args.file):
                    emit(issue(source, word))
        sys.stdout.buffer.flush()
        return 0
    except BrokenPipeError:
        return 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f"necklace: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
