"""Public CLI. All imports and runtime dependencies are Python standard library."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from . import __version__
from .interpreter import replay
from .model import InputError, MAX_SOURCE_BYTES, parse
from .report import check, dot_report, json_text, text_report


def positive(value):
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def read_source(path):
    if path == "-":
        raw = sys.stdin.buffer.read(MAX_SOURCE_BYTES + 1)
        name = "<stdin>"
    else:
        name = str(path)
        with open(path, "rb") as handle:
            raw = handle.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise InputError(f"source exceeds {MAX_SOURCE_BYTES} bytes", name)
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise InputError("source must be UTF-8 text", name) from error
    return parse(source, name)


def save_text(path, text, force=False):
    destination = Path(path)
    if destination.exists() and not force:
        raise InputError(f"output already exists: {destination}; use --force to replace it")
    if not destination.parent.is_dir():
        raise InputError(f"output directory does not exist: {destination.parent}; create it first")
    fd, temporary = tempfile.mkstemp(prefix=".borrow-lens-", dir=destination.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        if force:
            os.replace(temporary, destination)
        else:
            # Atomic no-clobber publication: a concurrent creator wins rather than being overwritten.
            os.link(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def parser():
    root = argparse.ArgumentParser(prog="borrow-lens", description="Inspect a custom ownership IR; not a Rust compiler.")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="parse, analyze, and independently execute a program")
    analyze.add_argument("source", help="UTF-8 .own file, or - for stdin")
    analyze.add_argument("--lifetime", choices=("nll", "lexical"), default="nll")
    analyze.add_argument("--input", action="append", default=[], metavar="NAME=true|false", help="restrict concrete inputs; static analysis remains conservative")
    analyze.add_argument("--max-steps", type=positive, default=10000, help="steps per input (default 10000)")
    analyze.add_argument("--max-states", type=positive, default=100000, help="total executed states (default 100000)")
    analyze.add_argument("--max-witnesses", type=positive, default=32)
    analyze.add_argument("--details", action="store_true", help="show CFG and loan regions in the text report")
    analyze.add_argument("--dot", metavar="FILE", help="export exact CFG as Graphviz DOT")
    analyze.add_argument("--dot-focus", metavar="D001", help="highlight one static why-live path in --dot; analysis results stay complete")
    analyze.add_argument("--witness-dir", metavar="DIR", help="save separately replayable witness JSON files")
    rerun = commands.add_parser("replay", help="verify a saved witness by independent re-execution")
    rerun.add_argument("source")
    rerun.add_argument("witness")
    for command in (analyze, rerun):
        command.add_argument("--format", choices=("text", "json"), default="text")
        command.add_argument("--output", metavar="FILE", help="save report instead of writing stdout")
        command.add_argument("--force", action="store_true", help="replace explicitly named existing exports")
    return root


def main(argv=None):
    options = parser().parse_args(argv)
    try:
        program = read_source(options.source)
        if options.command == "analyze":
            fixed_inputs = {}
            for binding in options.input:
                if binding.count("=") != 1 or binding.split("=", 1)[1] not in {"true", "false"}:
                    raise InputError(f"invalid input binding '{binding}'; use NAME=true or NAME=false", program.filename)
                name, value = binding.split("=", 1)
                if name in fixed_inputs:
                    raise InputError(f"duplicate input binding '{name}'", program.filename)
                fixed_inputs[name] = value == "true"
            result = check(program, options.lifetime, fixed_inputs, options.max_steps,
                           options.max_states, options.max_witnesses)
            exports = []
            if options.dot_focus and not options.dot:
                raise InputError("--dot-focus requires --dot FILE", program.filename)
            if options.dot:
                exports.append((options.dot, dot_report(program, result, options.dot_focus)))
            if options.witness_dir:
                directory = Path(options.witness_dir)
                directory.mkdir(parents=True, exist_ok=True)
                exports.extend((directory / f"{w['id']}.json", json_text(w)) for w in result["concrete"]["witnesses"])
            rendered = json_text(result) if options.format == "json" else text_report(program, result, options.details)
            exit_code = result["exit_code"]
        else:
            with open(options.witness, "rb") as handle:
                raw_witness = handle.read(32_000_001)
            if len(raw_witness) > 32_000_000:
                raise InputError("witness file exceeds 32 MB", options.witness)
            try:
                witness = json.loads(raw_witness)
            except (ValueError, UnicodeDecodeError, RecursionError) as error:
                raise InputError("witness JSON is invalid or nested too deeply", options.witness) from error
            result = replay(program, witness)
            result["verification_scope"] = "Source hash, input assignment, executed node path and first error; trace is freshly recomputed."
            rendered = (json_text(result) if options.format == "json" else
                        f"VERIFIED: {result['diagnostic']['code']} at {program.filename}:{result['diagnostic']['span']['line']}\n"
                        f"Re-executed {len(result['trace'])} steps. Cached witness trace was not trusted.\n")
            exit_code, exports = 0, []
        if options.output:
            exports.append((options.output, rendered))
        # Preflight all requested destinations before writing any export.
        resolved = [Path(p).resolve() for p, _ in exports]
        if len(resolved) != len(set(resolved)):
            raise InputError("two export options name the same output file")
        source_path = Path(options.source).resolve() if options.source != "-" else None
        if source_path in resolved:
            raise InputError("an export cannot overwrite its source program")
        for path in resolved:
            if not path.parent.is_dir() or path.is_dir():
                raise InputError(f"invalid output destination: {path}; its parent must exist and it must not be a directory")
        if not options.force:
            for path in resolved:
                if path.exists():
                    raise InputError(f"output already exists: {path}; use --force to replace it")
        for path, content in exports:
            save_text(path, content, options.force)
        if not options.output:
            sys.stdout.write(rendered)
        elif options.format != "json":
            sys.stderr.write(f"Saved {options.output}\n")
        return exit_code
    except (InputError, OSError, ValueError) as error:
        detail = error.as_dict() if isinstance(error, InputError) else {"code": "IO_ERROR", "message": str(error)}
        if options.format == "json":
            sys.stdout.write(json_text({"schema": "borrow-lens-error/v1", "status": "input_error", "error": detail, "exit_code": 2}))
        else:
            sys.stderr.write(f"ERROR: {error}\n")
            if isinstance(error, InputError) and error.hint:
                sys.stderr.write(f"Help: {error.hint}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
