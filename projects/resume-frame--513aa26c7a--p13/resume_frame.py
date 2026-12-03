#!/usr/bin/env python3
"""Run a JSON program, render its trace, or replay a saved execution."""
import argparse
import json
import sys
from pathlib import Path

from machine import Fault, Machine
from syntax import read, validate

FORMAT = "resume-frame/1"


def run(program, limit):
    validate(program)
    return Machine().run(program, limit)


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
    args = parser.parse_args(argv)
    try:
        if args.action == "replay":
            saved = read(args.archive)
            if not isinstance(saved, dict) or saved.get("format") != FORMAT:
                raise ValueError("unknown archive format")
            limit = saved.get("limit")
            if type(limit) is not int or limit < 1 or "program" not in saved or "result" not in saved:
                raise ValueError("incomplete archive or invalid limit")
            fresh = run(saved["program"], limit)
            if json.dumps(fresh, sort_keys=True) != json.dumps(saved["result"], sort_keys=True):
                raise ValueError("replay differs from saved result")
            print(f"replay OK | {len(fresh['trace'])} events | {fresh['steps']} steps")
            return 0
        if args.limit < 1:
            raise ValueError("limit must be positive")
        if args.export and args.export.resolve() == args.program.resolve():
            raise ValueError("export would overwrite the input program")
        program = read(args.program)
        result = run(program, args.limit)
        if args.export:
            archive = {"format": FORMAT, "program": program, "limit": args.limit, "result": result}
            args.export.write_text(json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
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
