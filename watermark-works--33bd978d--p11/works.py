"""Replay a JSONL event journal, optionally pausing at a recoverable checkpoint."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from engine import Engine
from records import fields, read_json


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load_snapshot(path):
    data = read_json(path.read_bytes())
    fields(data, "version prefix state checksum")
    checksum = data.pop("checksum")
    if type(data["version"]) is not int or data["version"] != 1 or digest(data) != checksum:
        raise ValueError("unsupported or damaged snapshot")
    prefix = data["prefix"]
    if not isinstance(prefix, str) or len(prefix) != 64:
        raise ValueError("invalid snapshot journal digest")
    return Engine.restore(data["state"]), prefix


def save_snapshot(path, engine, prefix):
    data = dict(version=1, prefix=prefix, state=engine.state())
    data["checksum"] = digest(data)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
            temp = f.name
            json.dump(data, f, sort_keys=True, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp and os.path.exists(temp):
            os.unlink(temp)


def replay(args, sink, snapshot_path):
    if args.save and (args.save.resolve() == args.log.resolve()
                      or (args.save.exists() and args.save.samefile(args.log))):
        raise ValueError("snapshot destination is the journal")
    if args.resume:
        engine, prefix = load_snapshot(args.resume)
        if args.width is not None or args.grace is not None:
            raise ValueError("restoring uses snapshot width and grace")
    else:
        engine = Engine(10 if args.width is None else args.width, 5 if args.grace is None else args.grace)
        prefix = None
    if args.through is not None and args.through < engine.offset:
        raise ValueError("--through must be at least the current offset")
    hasher = hashlib.sha256()
    with args.log.open("rb") as journal:
        for _ in range(engine.offset):
            raw = journal.readline()
            if not raw:
                raise ValueError("journal ends before snapshot offset")
            hasher.update(raw)
        if prefix is not None and prefix != hasher.hexdigest():
            raise ValueError("journal prefix differs from the snapshot")
        while args.through is None or engine.offset < args.through:
            raw = journal.readline()
            if not raw:
                if args.through is not None:
                    raise ValueError("journal ends before --through")
                break
            try:
                outputs = engine.apply(read_json(raw))
            except ValueError as err:
                raise ValueError(f"journal record {engine.offset + 1}: {err}") from err
            hasher.update(raw)
            for row in outputs:
                print(json.dumps(row, sort_keys=True), file=sink)
    sink.flush()
    if snapshot_path:
        save_snapshot(snapshot_path, engine, hasher.hexdigest())


def commit_bundle(args):
    target = args.bundle
    if target.exists() or target.is_symlink():
        raise ValueError("bundle destination exists; choose a new directory")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".watermark-") as temp:
        stage = Path(temp) / "chunk"
        stage.mkdir()
        with (stage / "output.jsonl").open("w", encoding="utf-8", newline="\n") as sink:
            replay(args, sink, stage / "state.json")
            os.fsync(sink.fileno())
        # The public name becomes visible only once both files exist.
        os.rename(stage, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="UTF-8 JSON Lines journal")
    parser.add_argument("--width", type=int, help="window width in integer ticks (default 10)")
    parser.add_argument("--grace", type=int, help="late admission duration in ticks (default 5)")
    parser.add_argument("--through", type=int, help="stop after this absolute record number")
    destinations = parser.add_mutually_exclusive_group()
    destinations.add_argument("--bundle", type=Path, help="publish output.jsonl and state.json together in a new directory")
    destinations.add_argument("--save", type=Path, help="write a JSON snapshot on successful completion")
    parser.add_argument("--resume", type=Path, help="resume against the same journal prefix")
    args = parser.parse_args()
    try:
        if args.bundle:
            commit_bundle(args)
        else:
            replay(args, sys.stdout, args.save)
    except (OSError, ValueError, RecursionError) as err:
        parser.exit(2, f"works: {err}\n")


if __name__ == "__main__":
    main()
