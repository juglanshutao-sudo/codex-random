"""A session holds a fixed question, candidates, and an append-only SQLite journal."""
import csv
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
PRAGMA user_version=1;
CREATE TABLE session (question TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE item (id TEXT PRIMARY KEY NOT NULL, label TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE event (
    id INTEGER PRIMARY KEY,
    time_utc TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('vote','undo')),
    winner TEXT REFERENCES item(id),
    loser TEXT REFERENCES item(id),
    target INTEGER UNIQUE REFERENCES event(id),
    note TEXT NOT NULL,
    CHECK ((kind='vote' AND winner IS NOT NULL AND loser IS NOT NULL AND winner<>loser AND target IS NULL)
        OR (kind='undo' AND winner IS NULL AND loser IS NULL AND target IS NOT NULL))
);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def clean(value, name, required=True):
    if value is None:
        raise ValueError(f"missing {name}")
    value = value.strip()
    if required and not value:
        raise ValueError(f"empty {name}")
    if any(not c.isprintable() for c in value):
        raise ValueError(f"{name} must be a single printable line")
    return value


def read_csv(path):
    items = []
    seen = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames not in (["id", "label"], ["id", "label", "detail"]):
            raise ValueError("CSV header must be id,label or id,label,detail")
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"extra CSV field at row {line}")
            ident = clean(row["id"], "candidate ID")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", ident) or ident in seen:
                raise ValueError(f"invalid or duplicate candidate ID at row {line}")
            seen.add(ident)
            items.append((ident, clean(row["label"], "label"), clean(row.get("detail",""), "detail", False)))
            if len(items) > 100:
                raise ValueError("use 2 to 100 candidates per session")
    if len(items) < 2:
        raise ValueError("use 2 to 100 candidates per session")
    return items


def create(path, question, csv_path):
    items = read_csv(csv_path)
    question = clean(question, "question")
    with open(path, "xb"):
        pass
    db = None
    try:
        db = sqlite3.connect(path)
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.execute("INSERT INTO session VALUES (?, ?)", (question, now()))
        db.executemany("INSERT INTO item VALUES (?, ?, ?)", items)
        db.commit()
    except BaseException:
        if db:
            db.close()
        os.unlink(path)
        raise
    finally:
        if db:
            db.close()
    return len(items)


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True)
    if db.execute("PRAGMA user_version").fetchone()[0] != 1:
        db.close()
        raise ValueError("unsupported Pairseat session format")
    db.execute("PRAGMA foreign_keys=ON")
    db.row_factory = sqlite3.Row
    return db


def session_record(db):
    rows = db.execute("SELECT question, created_utc FROM session LIMIT 2").fetchall()
    if not rows:
        raise ValueError("damaged database: missing session record")
    if len(rows) > 1:
        raise ValueError("damaged database: multiple session records")
    return dict(rows[0])


def snapshot(db):
    with db:
        db.execute("BEGIN")
        session = session_record(db)
        items = [dict(row) for row in db.execute("SELECT * FROM item ORDER BY rowid")]
        events = [dict(row) for row in db.execute("SELECT * FROM event ORDER BY id")]
    undone = {e["target"] for e in events if e["kind"] == "undo"}
    active = [e for e in events if e["kind"] == "vote" and e["id"] not in undone]
    return session, items, events, active


def vote(db, winner, loser, note):
    if winner == loser:
        raise ValueError("choose two different candidates")
    note = clean(note, "note", False)
    with db:
        db.execute("BEGIN IMMEDIATE")
        session_record(db)
        if db.execute("SELECT COUNT(*) FROM item WHERE id IN (?,?)", (winner, loser)).fetchone()[0] != 2:
            raise ValueError("unknown candidate ID")
        return db.execute("INSERT INTO event(time_utc,kind,winner,loser,note) VALUES (?,'vote',?,?,?)",
                          (now(), winner, loser, note)).lastrowid


def undo(db, target, note):
    if target is not None and not 1 <= target <= 2**63 - 1:
        raise ValueError("vote ID must be between 1 and 9223372036854775807")
    note = clean(note, "note", False)
    with db:
        db.execute("BEGIN IMMEDIATE")
        session_record(db)
        sql = """SELECT v.id FROM event v WHERE v.kind='vote' AND
                 NOT EXISTS (SELECT 1 FROM event u WHERE u.target=v.id)"""
        params = ()
        if target is not None:
            sql += " AND v.id=?"
            params = (target,)
        row = db.execute(sql + " ORDER BY v.id DESC LIMIT 1", params).fetchone()
        if row is None:
            raise ValueError("no matching active vote to undo")
        db.execute("INSERT INTO event(time_utc,kind,target,note) VALUES (?,'undo',?,?)",
                   (now(), row["id"], note))
        return row["id"]
