"""Command-line journal for persistent array histories."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from array_archive import Archive, Conflict, Error, flatten


def decode(raw):
    def unique(pairs):
        mapping = {}
        for k, v in pairs:
            if k in mapping:
                raise Error(f"duplicate JSON key: {k}")
            mapping[k] = v
        return mapping
    return json.loads(raw, object_pairs_hook=unique)


def execute(args):
    write = args.cmd in ("import", "apply")
    uri = Path(args.db).resolve().as_uri() + ("?mode=rwc" if write else "?mode=ro")
    with closing(sqlite3.connect(uri, uri=True, timeout=15)) as conn, conn:
        if write:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("CREATE TABLE IF NOT EXISTS events (sequence INTEGER PRIMARY KEY, event TEXT NOT NULL)")
        else:
            conn.execute("BEGIN")
        history = Archive()
        events = []
        for (raw,) in conn.execute("SELECT event FROM events ORDER BY sequence"):
            event = decode(raw)
            history.apply(event)
            events.append(event)
        if args.cmd == "diff":
            return history.diff(args.before, args.after)
        if args.cmd == "explain":
            return history.explain(args.version, int(args.index))
        if args.cmd == "export":
            return events
        if args.cmd == "graph":
            return [dict(id=v, parents=ps) for v,ps in history.parents.items()]
        if args.cmd == "show":
            return flatten(history.require(args.version))
        if args.cmd == "bases":
            return history.bases(args.left,args.right)
        if args.cmd == "preview":
            out = history.preview(args.base,args.left,args.right)
            return dict(conflicts=out.conflicts, visits=out.visits,
                        identity_decided_cells=out.skipped_cells)
        if args.cmd == "apply":
            incoming = [decode(args.event)]
        else:
            raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            incoming = decode(raw)
            if not isinstance(incoming,list) or not incoming:
                raise Error("import expects a nonempty JSON array of events")
        for index, event in enumerate(incoming):
            try:
                history.apply(event)
            except Conflict:
                raise
            except Error as exc:
                raise Error(f"incoming event {index + 1}: {exc}") from exc
            conn.execute("INSERT INTO events (event) VALUES (?)", (json.dumps(event),))
        return dict(applied=len(incoming), versions=len(history.roots), last=incoming[-1]["id"])


def main():
    parser = argparse.ArgumentParser(description="版本化整数数组：重放、分叉、审查冲突与合并")
    commands = parser.add_subparsers(dest="cmd", required=True)
    formats = {"import": ("file",), "apply": ("event",), "show": ("version",),
               "graph": (), "diff": ("before","after"), "explain": ("version","index"), "bases": ("left","right"), "preview": ("base","left","right"), "export": ()}
    for name, fields in formats.items():
        sub = commands.add_parser(name)
        sub.add_argument("db", help="SQLite 档案路径")
        for field in fields:
            sub.add_argument(field)
    try:
        out = execute(parser.parse_args())
    except Conflict as exc:
        print(json.dumps(dict(error=str(exc), conflicts=exc.spans),ensure_ascii=False),file=sys.stderr)
        return 3
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        print(json.dumps(dict(error=str(exc)),ensure_ascii=False),file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
