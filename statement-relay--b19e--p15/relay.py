#!/usr/bin/env python3
"""Statement Relay — import bank downloads and trace their effective entries."""
import argparse
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

from ledger import fold
from ofx_reader import Account, read_document
from fitid_trace import explain, print_trace

APP = 0x53524C59  # SRLY
COLUMNS = ["bankid", "branchid", "acctid", "accttype", "currency", "fitid", "root", "posted", "type", "amount", "name", "memo"]


def check_archive(db, create=False):
    identity, version = (db.execute("PRAGMA " + key).fetchone()[0] for key in ("application_id", "user_version"))
    if (identity, version) == (APP, 1):
        return
    if create and identity == version == 0 and not db.execute("SELECT 1 FROM sqlite_master").fetchone():
        db.execute("CREATE TABLE documents (sha256 TEXT PRIMARY KEY, body BLOB NOT NULL)")
        db.execute("CREATE TABLE aliases (sha256 TEXT NOT NULL REFERENCES documents, name TEXT NOT NULL, PRIMARY KEY(sha256, name))")
        db.execute(f"PRAGMA application_id={APP}")
        db.execute("PRAGMA user_version=1")
        return
    raise ValueError("expected a Statement Relay schema 1 database")


def ingest(path, files):
    added = 0
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        check_archive(db, create=True)
        for file in files:
            raw = file.read_bytes()
            key = hashlib.sha256(raw).hexdigest()
            try:
                read_document(raw)
            except ValueError as exc:
                raise ValueError(f"{file.name}: {exc}") from exc
            added += db.execute("INSERT OR IGNORE INTO documents VALUES (?, ?)", (key, raw)).rowcount
            db.execute("INSERT OR IGNORE INTO aliases VALUES (?, ?)", (key, file.name))
    return added


def raw_checked(digest, raw):
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"archive digest mismatch for {digest}")
    return raw


def snapshot(db):
    aliases = {}
    for digest, name in db.execute("SELECT sha256, name FROM aliases ORDER BY sha256, name"):
        aliases.setdefault(digest, []).append(name)
    for digest, raw in db.execute("SELECT sha256, CAST(body AS BLOB) FROM documents ORDER BY sha256"):
        try:
            version, statements = read_document(raw_checked(digest, raw))
        except ValueError as exc:
            raise ValueError(f"archived source {digest} ({', '.join(aliases[digest])}): {exc}") from exc
        yield digest, aliases[digest], version, statements


def summary(report):
    print(f"{len(report['sources'])} statement files | {len(report['active'])} active entries | "
          f"{report['repeated_observations']} repeated observations | {len(report['holds'])} held chains")
    for total in report["totals"]:
        print(f"  {total['bankid']}/{total['branchid']}/{total['acctid']}/{total['accttype']}: "
              f"{total['currency']} {total['movement']} net movement across {total['active']} active entries")
    for hold in report["holds"]:
        reasons = ", ".join(issue["code"] for issue in hold["issues"])
        print(f"  HOLD {hold['bankid']}/{hold['branchid']}/{hold['acctid']}/{hold['accttype']} "
              f"{' '.join(hold['ids'])}: {reasons}")
    if report["holds"]:
        print("Held components are excluded from active entries and movement.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("relay.sqlite"), help="local SQLite archive")
    commands = parser.add_subparsers(dest="command", required=True)
    load = commands.add_parser("import", help="atomically import or replay one or more OFX files")
    load.add_argument("files", type=Path, nargs="+")
    export = commands.add_parser("report", help="resolve the entire archive, writing results to stdout")
    export.add_argument("--format", choices=["summary", "csv", "json"], default="summary")
    export.add_argument("--require-clean", action="store_true", help="exit 3 if any chain is held, after writing the report")
    trace = commands.add_parser("trace", help="explain all corrections and source observations tied to one FITID")
    trace.add_argument("fitid")
    trace.add_argument("--format", choices=["summary", "json"], default="summary")
    for field in Account._fields:
        trace.add_argument("--" + field, help="limit results to this exact account field")
    source = commands.add_parser("source", help="write the original OFX bytes to stdout")
    source.add_argument("sha256")
    args = parser.parse_args(argv)
    try:
        if args.command == "import":
            print(f"Archived {ingest(args.db, args.files)} new file(s) from {len(args.files)} input(s).")
            return 0
        with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            check_archive(db)
            if args.command == "source":
                row = db.execute("SELECT CAST(body AS BLOB) FROM documents WHERE sha256=?", (args.sha256,)).fetchone()
                if row is None:
                    raise ValueError("unknown source SHA-256")
                sys.stdout.buffer.write(raw_checked(args.sha256, row[0]))
                return 0
            report = fold(snapshot(db))
        if args.command == "trace":
            filters = {f: getattr(args, f) for f in Account._fields if getattr(args, f) is not None}
            result = explain(report, args.fitid, filters)
            if args.format == "json":
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                print_trace(result)
            return 0
        if args.format == "json":
            print(json.dumps(report, indent=2, ensure_ascii=False))
        elif args.format == "csv":
            writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS, lineterminator="\r\n")
            writer.writeheader()
            writer.writerows(report["active"])
        else:
            summary(report)
        return 3 if args.require_clean and report["holds"] else 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"statement-relay: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
