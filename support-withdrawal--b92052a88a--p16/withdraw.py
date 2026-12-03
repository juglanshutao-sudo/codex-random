"""Replay ground Horn-rule changes, explain conclusions, or append a single edit."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from engine import Engine


def emit(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def save_new(path, value):
    # Link a complete staged file under a fresh name. Racing writers cannot clobber it.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        staged.write_text(emit(value), encoding="utf8")
        os.link(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def grounded(explanation):
    return {a["rule"] for a in explanation["alternatives"] if a["state"] == "grounded"}


def run(args):
    source = json.loads(Path(args.model).read_text(encoding="utf8"))
    engine = Engine(source)
    events = source.get("events", [])
    if not isinstance(events, list):
        raise ValueError("events must be an array")
    stop = args.at if args.at is not None else len(events)
    if not 0 <= stop <= len(events):
        raise ValueError("--at is the number of events to replay, between 0 and the log length")
    initial = sorted(engine.truth)
    checked = engine.audit()
    watches = getattr(args, "watch", [])
    rows = []
    history = events[:stop]
    if args.command == "step":
        history = history + [[args.op, args.target]]
    for index, event in enumerate(history, 1):
        before = {f: engine.explain(f) for f in watches}
        try:
            row = engine.step(event)
        except ValueError as error:
            raise ValueError(f"event {index}: {error}") from error
        row["full_scan_visits"] = engine.audit()
        row["step"] = index
        if watches:
            row["watched"] = []
            for fact, previous in before.items():
                after = engine.explain(fact)
                old, fresh = grounded(previous), grounded(after)
                after.update(lost_rules=sorted(old - fresh), kept_rules=sorted(old & fresh),
                             gained_rules=sorted(fresh - old), was_direct=previous["direct"])
                row["watched"].append(after)
        rows.append(row)
    if args.command == "explain":
        return engine.explain(args.fact)
    if args.command == "step":
        save_new(args.save, dict(source, events=history))
        return rows[-1]
    return {"initial": initial, "initial_full_scan_visits": checked, "steps": rows,
            "final": sorted(engine.truth)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    for name, desc in (("replay", "show all edits and their closure checks"),
                       ("explain", "inspect alternative proofs at a given step"),
                       ("step", "append one edit and save a new replayable file")):
        p = commands.add_parser(name, help=desc)
        p.add_argument("model", help="UTF-8 JSON model and optional event log")
        p.add_argument("--at", type=int, help="use this many recorded events (default: all)")
        if name == "explain":
            p.add_argument("fact")
        else:
            p.add_argument("--watch", action="append", default=[], help="track this fact's reasons")
        if name == "step":
            p.add_argument("op", choices=["add", "withdraw", "enable", "disable"])
            p.add_argument("target")
            p.add_argument("--save", type=Path, required=True, help="new log file")
    args = parser.parse_args()
    try:
        print(emit(run(args)), end="")
    except (OSError, ValueError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
