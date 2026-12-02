#!/usr/bin/env python3
"""Command-line interface to the Page Vault store."""
import argparse
import json
import os
import sys

from compaction import compact
from engine import Vault, create


def main():
    parser = argparse.ArgumentParser(description="Page Vault · ordered keys and crash recovery")
    parser.add_argument("database")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("init", help="create an empty database exclusively")
    batch = actions.add_parser("batch", help="apply an atomic JSON array of put/del operations")
    batch.add_argument("file", nargs="?", default="-", help="transaction file, or - for stdin")
    batch.add_argument("--crash-at", choices=["before-pages", "data-synced", "half-root",
                                               "root-written", "root-synced"],
                       help="lab mode: exit the process with code 81 at this boundary")
    actions.add_parser("get").add_argument("key")
    scan = actions.add_parser("scan", help="lower inclusive and upper exclusive")
    scan.add_argument("--start")
    scan.add_argument("--stop")
    actions.add_parser("check", help="walk both page graphs and identify the readable generations")
    snapshot = actions.add_parser("compact", help="copy both recoverable generations into a verified new file")
    snapshot.add_argument("destination", help="new filename in an existing directory")
    args = parser.parse_args()
    if args.action == "init":
        create(args.database)
        return {"generation": 0, "keys": 0}
    with Vault(args.database, writable=args.action == "batch") as db:
        if args.action == "compact":
            return compact(db, args.destination)
        if args.action == "batch":
            if args.file == "-":
                ops = json.load(sys.stdin)
            else:
                with open(args.file, encoding="utf-8") as file:
                    ops = json.load(file)
            def cut(event):
                if event == args.crash_at:
                    os._exit(81)
            return db.batch(ops, cut)
        if args.action == "get":
            return db.get(args.key)
        if args.action == "scan":
            return list(db.scan(args.start, args.stop))
        return db.check()


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(f"vault: {exc}")
