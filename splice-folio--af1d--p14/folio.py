"""Durable Unicode piece tables backed by SQLite. All offsets count code points."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

FORMAT = 0x53464F31  # SFO1
REVERSE_INDEX = "CREATE INDEX IF NOT EXISTS piece_origin ON pieces(origin,rev,source)"
SCHEMA = (
    "CREATE TABLE revisions(id INTEGER PRIMARY KEY, parent INTEGER REFERENCES revisions, "
    "born_on TEXT NOT NULL, operation TEXT NOT NULL, detail TEXT NOT NULL, size INTEGER NOT NULL)",
    "CREATE TABLE chunks(origin INTEGER PRIMARY KEY REFERENCES revisions, data BLOB NOT NULL)",
    "CREATE TABLE pieces(rev INTEGER REFERENCES revisions, pos INTEGER NOT NULL, "
    "origin INTEGER NOT NULL REFERENCES chunks, source INTEGER NOT NULL, count INTEGER NOT NULL, "
    "PRIMARY KEY(rev,pos)) WITHOUT ROWID",
    "CREATE TABLE branches(name TEXT PRIMARY KEY, head INTEGER NOT NULL REFERENCES revisions)",
    REVERSE_INDEX,
)


class FolioError(ValueError):
    pass


@dataclass(frozen=True)
class Piece:
    origin: int
    source: int
    count: int


def connect(path: Path, write: bool = False) -> sqlite3.Connection:
    uri = path.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro")
    db = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize(db, text):
    for statement in SCHEMA:
        db.execute(statement)
    db.execute(f"PRAGMA application_id={FORMAT}")
    db.execute("PRAGMA user_version=1")
    db.execute("INSERT INTO revisions VALUES(1,NULL,'main','init','',?)", (len(text),))
    if text:
        db.execute("INSERT INTO chunks VALUES(1,?)", (text.encode("utf-32-le"),))
        db.execute("INSERT INTO pieces VALUES(1,0,1,0,?)", (len(text),))
    db.execute("INSERT INTO branches VALUES('main',1)")


def check_format(db):
    if (db.execute("PRAGMA application_id").fetchone()[0] != FORMAT or
            db.execute("PRAGMA user_version").fetchone()[0] != 1):
        raise FolioError("expected a Splice Folio format-1 database")


def revision(db, ref):
    if re.fullmatch(r"r[0-9]+", ref):
        # Use text for bound parameters so even a mistyped enormous ID is a clean miss.
        row = db.execute("SELECT id,size FROM revisions WHERE id=?", (ref[1:],)).fetchone()
    else:
        row = db.execute("SELECT id,size FROM branches JOIN revisions ON id=head "
                         "WHERE name=?", (ref,)).fetchone()
    if row is None:
        raise FolioError(f"unknown branch or revision: {ref}")
    return row["id"], row["size"]


def branch(db, name, ref):
    if (not re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", name)
            or re.fullmatch(r"r[0-9]+", name)):
        raise FolioError("branch name must be a 1–64 character ASCII identifier; r<number> is reserved")
    if db.execute("SELECT 1 FROM branches WHERE name=?", (name,)).fetchone():
        raise FolioError(f"branch already exists: {name}")
    rev, _ = revision(db, ref)
    db.execute("INSERT INTO branches VALUES(?,?)", (name, rev))
    return rev


def bounds(size, start, end):
    if not 0 <= start <= end <= size:
        raise FolioError(f"range [{start},{end}) outside 0..{size} or reversed")


def spans(db, rev, start, end):
    """Yield the clipped pieces that intersect [start,end), including a partial first piece."""
    if start == end:
        return
    cursor = db.execute(
        "SELECT pos,origin,source,count FROM pieces WHERE rev=? "
        "AND pos>= (SELECT max(pos) FROM pieces WHERE rev=? AND pos<=?) "
        "AND pos<? ORDER BY pos", (rev, rev, start, end))
    expected = start
    for pos, origin, source, count in cursor:
        left, right = max(start, pos), min(end, pos + count)
        if left != expected or right <= left or source < 0:
            raise FolioError(f"damaged piece map at r{rev} offset {expected}")
        yield left, Piece(origin, source + left - pos, right - left)
        expected = right
    if expected != end:
        raise FolioError(f"incomplete piece map at r{rev} offset {expected}")


def fragment(db, piece):
    # BLOB offsets are bytes. Fixed-width storage preserves NUL and allows indexed slicing.
    length = 4 * piece.count
    row = db.execute("SELECT substr(data,?,?) FROM chunks WHERE origin=?",
                     (4 * piece.source + 1, length, piece.origin)).fetchone()
    where = f"r{piece.origin}[{piece.source},{piece.source + piece.count})"
    if row is None or not isinstance(row[0], bytes) or len(row[0]) != length:
        raise FolioError(f"missing or truncated source chunk at {where}")
    try:
        return row[0].decode("utf-32-le")
    except UnicodeDecodeError as exc:
        raise FolioError(f"invalid UTF-32 in source chunk at {where}") from exc


def canonical(pieces):
    pending = None
    for piece in pieces:
        if (pending and pending.origin == piece.origin and
                pending.source + pending.count == piece.source):
            pending = Piece(pending.origin, pending.source, pending.count + piece.count)
        else:
            if pending:
                yield pending
            pending = piece
    if pending:
        yield pending


def splice(db, name, start, end, *, text=None, donor=None, expect=None):
    """Replace [start,end) by literal text or by a donor ref/start/end triple."""
    if (text is None) == (donor is None):
        raise FolioError("supply one text or donor range")
    row = db.execute("SELECT head,size FROM branches JOIN revisions ON id=head "
                     "WHERE name=?", (name,)).fetchone()
    if row is None:
        raise FolioError(f"unknown target branch: {name}")
    parent, size = row
    if expect is not None and expect != f"r{parent}":
        raise FolioError(f"branch {name} is at r{parent}, expected {expect}")
    bounds(size, start, end)
    if donor is not None:
        ref, first, last = donor
        source_rev, source_size = revision(db, ref)
        bounds(source_size, first, last)
        inserted = (p for _, p in spans(db, source_rev, first, last))
        insert_len = last - first
        operation = "graft"
        detail = f"[{start},{end}) <- r{source_rev}[{first},{last})"
    else:
        insert_len = len(text)
        operation = "splice"
        detail = f"[{start},{end}) <- {insert_len} code points"
    new_size = size - (end - start) + insert_len
    new = db.execute("INSERT INTO revisions(parent,born_on,operation,detail,size) "
                     "VALUES(?,?,?,?,?)", (parent, name, operation, detail, new_size)).lastrowid
    if donor is None:
        inserted = []
        if text:
            db.execute("INSERT INTO chunks VALUES(?,?)", (new, text.encode("utf-32-le")))
            inserted = [Piece(new, 0, insert_len)]

    def updated():
        yield from (p for _, p in spans(db, parent, 0, start))
        yield from inserted
        yield from (p for _, p in spans(db, parent, end, size))

    pos = 0
    for p in canonical(updated()):
        db.execute("INSERT INTO pieces VALUES(?,?,?,?,?)", (new, pos, p.origin, p.source, p.count))
        pos += p.count
    if pos != new_size:
        raise FolioError("inconsistent piece lengths")
    db.execute("UPDATE branches SET head=? WHERE name=?", (new, name))
    return new


def anchor(db, ref, offset):
    rev, size = revision(db, ref)
    if not 0 <= offset < size:
        raise FolioError(f"offset {offset} names no code point in length {size}")
    [(_, piece)] = spans(db, rev, offset, offset + 1)
    return rev, piece, fragment(db, piece)


def source_positions(db, rev, origin, source):
    """Map one source code point to all its logical occurrences in a target snapshot."""
    matches = db.execute("SELECT pos + (? - source) AS logical FROM pieces "
                         "WHERE origin=? AND rev=? AND source<=? AND source+count>? "
                         "ORDER BY logical", (source, origin, rev, source, source))
    return [row[0] for row in matches]
