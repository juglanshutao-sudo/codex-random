#!/usr/bin/env python3
"""Run a JSON program, render its trace, or replay a saved execution."""
import argparse
import json
import os
import stat
import tempfile
import sys
from pathlib import Path

from machine import Fault, Machine
from syntax import read, validate
from trace_report import lifetimes, describe

FORMAT = "resume-frame/1"


def run(program, limit):
    validate(program)
    return Machine().run(program, limit)


def save_archive(source, destination, archive):
    # Preserve the effect of exporting through a symlink to a distinct file.
    # os.replace then switches a complete ordinary file into place in one step.
    target = destination.resolve()
    try:
        metadata = target.stat()
    except FileNotFoundError:
        metadata = None
    if metadata is not None:
        if os.path.samestat(source.stat(), metadata):
            raise ValueError("export would overwrite the input program")
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("export destination must be a regular file")

    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=".resume-frame-", delete=False) as stream:
            pending = Path(stream.name)
            if metadata is not None:
                os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode) & 0o777)
            json.dump(archive, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def format_event(event):
    key = event["event"]
    origin = event["path"] or "<root>"
    if key == "perform":
        if event["handler"] is None:
            return f"{key} {event['op']}({event['arg']}) at {origin} → unhandled"
        frames = " ".join(f"#{f['id']}:{f['kind']}" for f in event["captured"])
        return (f"{key} {event['op']}({event['arg']}) at {origin} → handler #{event['handler']}, "
                f"k{event['handle']} [{frames}]")
    if key == "return":
        return f"return {event['value']} to handler #{event['handler']} at {origin}"
    if key == "resume":
        frames = " ".join(f"#{i}" for i in event["restored"])
        return f"resume k{event['handle']}({event['value']}) at {origin} [{frames}]"
    return f"resume-return k{event['handle']} → {event['value']} at {origin}"


def verified_result(archive):
    saved = read(archive)
    if not isinstance(saved, dict) or saved.get("format") != FORMAT:
        raise ValueError("unknown archive format")
    limit = saved.get("limit")
    if type(limit) is not int or limit < 1 or "program" not in saved or "result" not in saved:
        raise ValueError("incomplete archive or invalid limit")
    fresh = run(saved["program"], limit)
    if json.dumps(fresh, sort_keys=True) != json.dumps(saved["result"], sort_keys=True):
        raise ValueError("replay differs from saved result")
    return fresh


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    execute = sub.add_parser("run", help="evaluate a program")
    execute.add_argument("program", type=Path)
    execute.add_argument("--limit", type=int, default=100000)
    execute.add_argument("--trace", action="store_true", help="render numbered effect events as text")
    execute.add_argument("--export", type=Path, help="save program, bound and full execution in one JSON file")
    replay = sub.add_parser("replay", help="re-execute an exported run and compare every event")
    replay.add_argument("archive", type=Path)
    inspect = sub.add_parser("inspect", help="follow captures, forwarding and resume calls in a verified archive")
    inspect.add_argument("archive", type=Path)
    inspect.add_argument("--at", type=int, help="inspect just after event N (0 is the starting state)")
    inspect.add_argument("--handle", type=int, help="focus on one numeric continuation ID")
    inspect.add_argument("--json", action="store_true", help="emit the structured lifetime report")
    args = parser.parse_args(argv)
    try:
        if args.action == "replay":
            fresh = verified_result(args.archive)
            print(f"replay OK | {len(fresh['trace'])} events | {fresh['steps']} steps")
            return 0
        if args.action == "inspect":
            result = verified_result(args.archive)
            report = lifetimes(result, args.at, args.handle)
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else describe(report))
            return 0
        if args.limit < 1:
            raise ValueError("limit must be positive")
        program = read(args.program)
        result = run(program, args.limit)
        if args.export:
            archive = {"format": FORMAT, "program": program, "limit": args.limit, "result": result}
            save_archive(args.program, args.export, archive)
        if args.trace:
            for i, event in enumerate(result["trace"], 1):
                print(f"{i:>3}  {format_event(event)}")
            print(json.dumps({k: v for k, v in result.items() if k != "trace"}, ensure_ascii=False))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return int("error" in result)
    except Fault as error:
        print(json.dumps({"error": error.info}, ensure_ascii=False), file=sys.stderr)
    except (OSError, ValueError, RecursionError) as error:
        print(json.dumps({"error": {"kind": "input", "detail": str(error)}}, ensure_ascii=False), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
