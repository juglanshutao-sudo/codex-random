"""Issue durable receipts for multipart BagIt arrivals. Python 3.10+ on POSIX."""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from bagcheck import IntakeError, MAX_PART, verify

APP_ID = 0x42505254
SCHEMA_VERSION = 2
TABLE = """CREATE TABLE receipt (
    id INTEGER PRIMARY KEY, utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    sender TEXT NOT NULL, group_id TEXT NOT NULL, ordinal INTEGER NOT NULL,
    total INTEGER, external TEXT, fingerprint TEXT NOT NULL, files INTEGER NOT NULL,
    octets INTEGER NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL
)"""


def upgrade_v1(db):
    db.execute("""CREATE TABLE settlement (
        id INTEGER PRIMARY KEY,
        conflict_receipt INTEGER NOT NULL UNIQUE REFERENCES receipt(id),
        utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        operator TEXT NOT NULL, reason TEXT NOT NULL,
        decision TEXT NOT NULL CHECK(decision = 'keep_original')
    )""")
    # Historical receipts and decisions can only be appended through this schema.
    for table in ("receipt", "settlement"):
        for action in ("UPDATE", "DELETE"):
            db.execute(f"""CREATE TRIGGER freeze_{table}_{action.lower()}
                       BEFORE {action} ON {table}
                       BEGIN SELECT RAISE(ABORT, 'append-only evidence'); END""")
    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")


def check_schema(db, mode):
    app_id = db.execute("PRAGMA application_id").fetchone()[0]
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if app_id == APP_ID and version in (1, SCHEMA_VERSION):
        if mode != "ro" and version == 1:
            upgrade_v1(db)
            return SCHEMA_VERSION
        return version
    exists = db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
    if mode != "rwc" or exists or app_id or version:
        raise IntakeError("unrecognized ledger or unsupported schema version")
    db.execute(TABLE)
    db.execute("CREATE INDEX receipt_group ON receipt(sender, group_id, id)")
    db.execute(f"PRAGMA application_id={APP_ID}")
    upgrade_v1(db)
    return SCHEMA_VERSION


@contextmanager
def ledger_transaction(ledger, mode):
    uri = ledger.resolve().as_uri() + "?mode=" + mode
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None, timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN" if mode == "ro" else "BEGIN IMMEDIATE")
        version = check_schema(db, mode)
        yield db, version
        db.commit()


def settlements(db, version, sender, group):
    if version == 1:
        return []
    return [dict(row) for row in db.execute("""
        SELECT s.* FROM settlement s JOIN receipt r ON r.id=s.conflict_receipt
        WHERE r.sender=? AND r.group_id=? ORDER BY s.id""", (sender, group))]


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


def summary(rows, decisions):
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
    settled = {decision["conflict_receipt"] for decision in decisions}
    unresolved = [receipt for receipt in conflicts if receipt not in settled]
    if unresolved:
        state = "needs_review"
    elif total is None:
        state = "unknown_total"
    else:
        state = "incomplete" if gaps else "complete"
    return dict(sender=rows[0]["sender"], group=rows[0]["group_id"], state=state,
                total=total, unknown_tail=total is None, received=[parts[n] for n in ordered],
                missing_ranges=gaps, conflict_receipts=conflicts, receipt_count=len(rows),
                unresolved_conflict_receipts=unresolved, settled_conflict_receipts=sorted(settled),
                last_receipt=rows[-1]["id"], last_settlement=decisions[-1]["id"] if decisions else None)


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
    with ledger_transaction(ledger, "rwc") as (db, version):
        rows = receipts(db, sender, part.group)
        decision, reason = decide(rows, part)
        receipt_id = db.execute(
            """INSERT INTO receipt(sender,group_id,ordinal,total,external,fingerprint,
                                   files,octets,decision,reason) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (sender, part.group, part.ordinal, part.total, part.external, part.fingerprint,
             part.files, part.octets, decision, json.dumps(reason))).lastrowid
        rows = receipts(db, sender, part.group)
        state = summary(rows, settlements(db, version, sender, part.group))
        event = dict(receipt=receipt_id, utc=rows[-1]["utc"], decision=decision,
                     reason=reason, part=asdict(part), status=state)
    return event


def query(ledger, sender, group, history):
    with ledger_transaction(ledger, "ro") as (db, version):
        rows = receipts(db, sender, group)
        decisions = settlements(db, version, sender, group)
        state = summary(rows, decisions)
        if history:
            for row in rows:
                row["reason"] = json.loads(row["reason"])
            state.update(events=rows, settlements=decisions)
        return state


def audit_text(value, label):
    if not value.strip() or not value.isprintable():
        raise IntakeError(f"supply a nonempty printable {label}")
    return value.strip()


def settle(ledger, sender, group, receipt_id, operator, reason):
    operator = audit_text(operator, "operator")
    reason = audit_text(reason, "reason")
    if not 1 <= receipt_id <= MAX_PART:
        raise IntakeError("receipt ID outside valid range")
    with ledger_transaction(ledger, "rw") as (db, version):
        conflict = db.execute(
            "SELECT decision FROM receipt WHERE id=? AND sender=? AND group_id=?",
            (receipt_id, sender, group)).fetchone()
        if conflict is None or conflict["decision"] != "conflict":
            raise IntakeError("no such conflict receipt for this sender and group")
        existing = db.execute(
            "SELECT * FROM settlement WHERE conflict_receipt=?", (receipt_id,)).fetchone()
        if existing is None:
            db.execute("""INSERT INTO settlement(conflict_receipt,operator,reason,decision)
                       VALUES(?,?,?,'keep_original')""", (receipt_id, operator, reason))
            outcome = "settled"
        elif (existing["operator"], existing["reason"]) == (operator, reason):
            outcome = "already_settled"
        else:
            raise IntakeError(f"conflict already settled by decision {existing['id']}; see history")
        decisions = settlements(db, version, sender, group)
        record = next(item for item in decisions if item["conflict_receipt"] == receipt_id)
        status = summary(receipts(db, sender, group), decisions)
        return dict(outcome=outcome, settlement=record, status=status)


STATES = ("complete", "incomplete", "unknown_total", "needs_review")


def inventory(ledger, sender, state_filter=None):
    counts = dict.fromkeys(STATES, 0)
    groups = []
    with ledger_transaction(ledger, "ro") as (db, version):
        names = db.execute("SELECT DISTINCT group_id FROM receipt WHERE sender=? ORDER BY group_id", (sender,))
        for (group,) in names:
            state = summary(receipts(db, sender, group), settlements(db, version, sender, group))
            counts[state["state"]] += 1
            if state_filter is not None and state["state"] != state_filter:
                continue
            groups.append({k: state[k] for k in (
                "group", "state", "total", "unknown_tail", "missing_ranges",
                "unresolved_conflict_receipts", "settled_conflict_receipts", "receipt_count",
                "last_receipt", "last_settlement"
            )} | {"received_count": len(state["received"])})
    return dict(sender=sender, state_filter=state_filter, counts=counts, groups=groups)


def export_group(ledger, sender, group, output):
    state = query(ledger, sender, group, history=True)
    if state["state"] != "complete":
        raise IntakeError(f"closing export requires a complete group, current state {state['state']}")
    # SQLite can create these files lazily, so even an absent sidecar name is reserved.
    ledger_path = str(ledger.resolve())
    if str(output.resolve()) in {ledger_path + suffix for suffix in ("", "-wal", "-shm", "-journal")}:
        raise IntakeError("choose an output distinct from the ledger and its sidecars")
    manifest = dict(format="accession-group-closure/1", **state)
    data = (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    # Publish complete bytes under a new name. link() fails atomically if any entry exists.
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".accession-export-") as staging:
        staging.write(data)
        staging.flush()
        os.fsync(staging.fileno())
        try:
            os.link(staging.name, output)
        except FileExistsError as exc:
            raise IntakeError(f"output already exists: {str(output)!r}") from exc
    return dict(sender=sender, group=group, output=str(output), sha256=hashlib.sha256(data).hexdigest(),
                last_receipt=state["last_receipt"], last_settlement=state["last_settlement"],
                parts=len(state["received"]), receipt_count=state["receipt_count"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True, help="SQLite file outside the staged bags")
    parser.add_argument("--sender", required=True, help="receiver's stable depositor namespace")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("receive", help="validate a staged directory and issue a receipt").add_argument("bag", type=Path)
    for name in ("status", "history"):
        commands.add_parser(name, help=f"show group {name}").add_argument("group")
    keep = commands.add_parser("settle", help="retain original receipts and dismiss a verified mistaken conflict")
    keep.add_argument("group")
    keep.add_argument("receipt", type=int, help="conflicting receipt ID")
    keep.add_argument("--operator", required=True)
    keep.add_argument("--reason", required=True, help="document the confirmation or case reference")
    listing = commands.add_parser("inventory", help="list all groups for the sender in one snapshot")
    listing.add_argument("--state", choices=STATES, help="limit group rows to one state")
    export = commands.add_parser("export", help="write a new closing-manifest file for a complete group")
    export.add_argument("group")
    export.add_argument("--out", type=Path, required=True, help="new local JSON file")
    args = parser.parse_args(argv)
    try:
        if not args.sender.strip() or any(ord(ch) < 32 for ch in args.sender):
            raise IntakeError("supply a nonempty sender without control characters")
        if args.command == "receive":
            result = receive(args.ledger, args.sender, args.bag)
        elif args.command == "inventory":
            result = inventory(args.ledger, args.sender, args.state)
        elif args.command == "export":
            result = export_group(args.ledger, args.sender, args.group, args.out)
        elif args.command == "settle":
            result = settle(args.ledger, args.sender, args.group, args.receipt, args.operator, args.reason)
        else:
            result = query(args.ledger, args.sender, args.group, args.command == "history")
    except (IntakeError, OSError, sqlite3.Error, UnicodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result.get("decision") == "conflict" else 0


if __name__ == "__main__":
    sys.exit(main())
