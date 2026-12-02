"""Command-line operations on UTF-8 replica snapshots and log packets."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

from . import Invalid, Replica


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read(path):
    with Path(path).open(encoding="utf-8") as stream:
        raw = json.load(stream, object_pairs_hook=unique_pairs)
    if not isinstance(raw, dict):
        raise Invalid("expected a JSON object")
    return raw


def write(path, data):
    # Same-directory replacement keeps the old complete snapshot on failure.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                         delete=False) as stream:
            tmp = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


@contextmanager
def write_lock(path):
    with (path.parent / (path.name + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def show_json(value):
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


def parser():
    arg = argparse.ArgumentParser(prog="python3 -m folio", description=__doc__)
    cmds = arg.add_subparsers(dest="action", required=True)
    def cmd(action, help_text):
        sub = cmds.add_parser(action, help=help_text)
        sub.add_argument("state", type=Path, help="local replica snapshot")
        return sub
    new = cmd("new", "start a document")
    new.add_argument("--doc", help="document ID (default: random UUID)")
    new.add_argument("--actor", required=True)
    source = new.add_mutually_exclusive_group()
    source.add_argument("--text", default="")
    source.add_argument("--text-file", type=Path, help="UTF-8 source; preserve line endings")
    fork = cmd("fork", "create a second writable replica")
    fork.add_argument("dest", type=Path)
    fork.add_argument("--actor", required=True)
    ins = cmd("insert", "insert before a zero-based visible scalar position")
    ins.add_argument("index", type=int)
    ins.add_argument("text")
    cut = cmd("delete", "delete a range of visible scalars")
    cut.add_argument("index", type=int)
    cut.add_argument("count", type=int)
    cmd("text", "write exact visible text to stdout")
    cmd("inspect", "inspect causal state, nodes and outstanding dependencies")
    cmd("vector", "write a document-bound receipt to stdout")
    send = cmd("export", "write a replayable log packet to stdout")
    send.add_argument("--since", type=Path, help="recipient's vector JSON file")
    admit = cmd("import", "apply a log packet, including any unresolved records")
    admit.add_argument("packet", type=Path, nargs="+", help="one or more packets to commit together")
    return arg


def run(args):
    path = args.state.resolve()
    if args.action in ("new", "fork"):
        dest = path if args.action == "new" else args.dest.resolve()
        with write_lock(dest):
            if dest.exists():
                raise Invalid(f"destination already exists: {dest}")
            if args.action == "new":
                replica = Replica(args.doc if args.doc is not None else uuid.uuid4().hex, args.actor)
                text = args.text_file.read_bytes().decode("utf-8") if args.text_file else args.text
                replica.insert(0, text)
            else:
                replica = Replica.restore(read(path)).fork(args.actor)
            write(dest, replica.snapshot())
        return
    if args.action in ("insert", "delete", "import"):
        with write_lock(path):
            replica = Replica.restore(read(path))
            if args.action == "insert":
                replica.insert(args.index, args.text)
            elif args.action == "delete":
                replica.delete(args.index, args.count)
            else:
                replica.receive_many(read(src) for src in args.packet)
            write(path, replica.snapshot())
        return
    replica = Replica.restore(read(path))
    if args.action == "text":
        sys.stdout.buffer.write(replica.text.encode("utf-8"))
    elif args.action == "vector":
        show_json(replica.receipt())
    elif args.action == "export":
        show_json(replica.export(read(args.since) if args.since else None))
    else:
        show_json(replica.inspect())


def main():
    try:
        run(parser().parse_args())
    except (OSError, ValueError, RecursionError) as err:
        print(f"folio: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
