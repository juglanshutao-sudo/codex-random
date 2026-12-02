"""Issue durable receipts for multipart BagIt arrivals. Python 3.10+ on POSIX."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from bagcheck import IntakeError, verify

APP_ID = 0x42505254
SCHEMA_VERSION = 1
TABLE = """CREATE TABLE receipt (
    id INTEGER PRIMARY KEY, utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    sender TEXT NOT NULL, group_id TEXT NOT NULL, ordinal INTEGER NOT NULL,
    total INTEGER, external TEXT, fingerprint TEXT NOT NULL, files INTEGER NOT NULL,
    octets INTEGER NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL
)"""


def check_schema(db, initialize):
    app_id = db.execute("PRAGMA application_id").fetchone()[0]
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if app_id == APP_ID and version == SCHEMA_VERSION:
        return
    exists = db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
    if not initialize or exists or app_id or version:
        raise IntakeError("unrecognized ledger or unsupported schema version")
    db.execute(TABLE)
    db.execute("CREATE INDEX receipt_group ON receipt(sender, group_id, id)")
    db.execute(f"PRAGMA application_id={APP_ID}")
    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")


def receipts(db, sender, group):
    return [dict(row) for row in db.execute(
        "SELECT * FROM receipt WHERE sender=? AND group_id=? ORDER BY id", (sender, group))]


def group_state(rows):
    parts = {}
    total = None
    conflicts = []
    for row in rows:
        if row["decision"] == "conflict":
            conflicts.append(row["id"])
            continue
        n = row["ordinal"]
        if n not in parts:
            parts[n] = dict(ordinal=n, external=row["external"], fingerprint=row["fingerprint"],
                            first_receipt=row["id"])
        if row["external"]:
            parts[n]["external"] = row["external"]
        if row["total"] is not None:
            total = row["total"]
    return parts, total, conflicts


def summary(rows):
    if not rows:
        raise IntakeError("unknown group for this sender")
    parts, total, conflicts = group_state(rows)
    ordered = sorted(parts)
    bound = total if total is not None else max(ordered, default=0)
    gaps = []
    previous = 0
    for ordinal in [*ordered, bound + 1]:
        if ordinal > previous + 1:
            gaps.append([previous + 1, ordinal - 1])
        previous = ordinal
    if conflicts:
        state = "needs_review"
    elif total is None:
        state = "unknown_total"
    else:
        state = "incomplete" if gaps else "complete"
    return dict(sender=rows[0]["sender"], group=rows[0]["group_id"], state=state,
                total=total, unknown_tail=total is None, received=[parts[n] for n in ordered],
                missing_ranges=gaps, conflict_receipts=conflicts, receipt_count=len(rows))


def decide(rows, part):
    parts, total, _ = group_state(rows)
    reasons = []
    if part.total is not None and total is not None and part.total != total:
        reasons.append("declared_total_disagrees")
    if total is not None and part.ordinal > total:
        reasons.append("ordinal_above_known_total")
    if part.total is not None and max(parts, default=0) > part.total:
        reasons.append("declared_total_below_received_ordinal")
    previous = parts.get(part.ordinal)
    if previous:
        if previous["fingerprint"] != part.fingerprint:
            reasons.append("ordinal_payload_changed")
        if previous["external"] and part.external and previous["external"] != part.external:
            reasons.append("ordinal_external_identifier_changed")
    if reasons:
        return "conflict", reasons
    return ("retransmission" if previous else "accepted"), []


def receive(ledger, sender, bag):
    if ledger.resolve().is_relative_to(bag.resolve()):
        raise IntakeError("choose a ledger outside the staged bag")
    part = verify(bag)
    with closing(sqlite3.connect(ledger, isolation_level=None, timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        check_schema(db, True)
        rows = receipts(db, sender, part.group)
        decision, reason = decide(rows, part)
        receipt_id = db.execute(
            """INSERT INTO receipt(sender,group_id,ordinal,total,external,fingerprint,
                                   files,octets,decision,reason) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (sender, part.group, part.ordinal, part.total, part.external, part.fingerprint,
             part.files, part.octets, decision, json.dumps(reason))).lastrowid
        rows = receipts(db, sender, part.group)
        state = summary(rows)
        event = dict(receipt=receipt_id, utc=rows[-1]["utc"], decision=decision,
                     reason=reason, part=asdict(part), status=state)
        db.commit()
    return event


def query(ledger, sender, group, history):
    with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        check_schema(db, False)
        rows = receipts(db, sender, group)
        state = summary(rows)
        if history:
            for row in rows:
                row["reason"] = json.loads(row["reason"])
            state["events"] = rows
        return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True, help="SQLite file outside the staged bags")
    parser.add_argument("--sender", required=True, help="receiver's stable depositor namespace")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("receive", help="validate a staged directory and issue a receipt").add_argument("bag", type=Path)
    for name in ("status", "history"):
        commands.add_parser(name, help=f"show group {name}").add_argument("group")
    args = parser.parse_args(argv)
    try:
        if not args.sender.strip() or any(ord(ch) < 32 for ch in args.sender):
            raise IntakeError("supply a nonempty sender without control characters")
        if args.command == "receive":
            result = receive(args.ledger, args.sender, args.bag)
        else:
            result = query(args.ledger, args.sender, args.group, args.command == "history")
    except (IntakeError, OSError, sqlite3.Error, UnicodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result.get("decision") == "conflict" else 0


if __name__ == "__main__":
    sys.exit(main())
