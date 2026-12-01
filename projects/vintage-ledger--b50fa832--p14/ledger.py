"""A one-table publication ledger. All monetary arithmetic uses scaled integers."""
import csv
import hashlib
import io
import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

FORMATS = {"day": r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "month": r"[0-9]{4}-(0[1-9]|1[0-2])",
           "quarter": r"[0-9]{4}-Q[1-4]"}
SCHEMA = """
create table config(unit text not null, scale integer not null, releases text not null, periods text not null);
create table edition(seq integer primary key, vintage text not null, mode text not null,
    name text not null, sha text not null, loaded text not null, previous integer,
    body blob not null);
create index vintage_editions on edition(vintage, seq);
pragma user_version=1;
"""

class Invalid(ValueError):
    pass

def stamp(value, grain):
    if not re.fullmatch(FORMATS[grain], value) or value.startswith("0000"):
        raise Invalid(f"{value!r} is not a valid {grain}")
    if grain == "day":
        date.fromisoformat(value)
    return value

def fixed(value, scale):
    sign = "-" if value < 0 else ""
    if not scale:
        return str(value)
    whole, fraction = divmod(abs(value), 10**scale)
    return f"{sign}{whole}.{fraction:0{scale}d}"

def number(raw, scale):
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise Invalid(f"invalid decimal {raw!r}")
    whole, _, frac = raw.lstrip("-").partition(".")
    if frac[scale:].strip("0"):
        raise Invalid(f"{raw!r} needs more than {scale} decimal places")
    amount = int(whole + frac[:scale].ljust(scale, "0"))
    return -amount if raw.startswith("-") else amount

def read_csv(body, cfg, mode):
    if mode not in ("full", "patch"):
        raise Invalid("mode must be full or patch")
    reader = csv.reader(io.StringIO(body.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if header != ["key", "period", "op", "value"]:
        raise Invalid("expected literal CSV header key,period,op,value")
    items = {}
    while True:
        line = reader.line_num + 1
        row = next(reader, None)
        if row is None:
            break
        try:
            if len(row) != 4:
                raise Invalid("expected four fields")
            key, period, op, raw = row
            if not key or key.strip() != key or any(ord(c) < 32 for c in key):
                raise Invalid("key must have visible text without edge spaces or controls")
            pair = key, stamp(period, cfg["periods"])
            if pair in items:
                raise Invalid(f"duplicate observation {pair!r}")
            if op == "set":
                amount = number(raw, cfg["scale"])
            elif op in ("null", "delete") and raw == "":
                if op == "delete" and mode == "full":
                    raise Invalid("full snapshot encodes deletion by omission")
                amount = None
            else:
                raise Invalid("use set with a decimal or null/delete with an empty value")
            items[pair] = (op, amount, line)
        except ValueError as exc:
            raise Invalid(f"CSV line {line}: {exc}") from exc
    return items

def validate_config(unit, scale, releases, periods):
    if not isinstance(unit, str) or not unit.strip() or not isinstance(scale, int) or not 0 <= scale <= 18:
        raise Invalid("supply a nonempty unit and scale 0 to 18")
    if releases not in FORMATS or periods not in FORMATS:
        raise Invalid("unknown period or release grain")

def initialize(path, unit, scale, releases, periods):
    validate_config(unit, scale, releases, periods)
    # Reserve a new file exclusively, so init never mutates a preexisting database.
    with Path(path).open("xb"):
        pass
    db = sqlite3.connect(path)
    try:
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.execute("insert into config values(?,?,?,?)", (unit, scale, releases, periods))
        db.commit()
    finally:
        db.close()

def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=20)
    db.row_factory = sqlite3.Row
    if db.execute("pragma user_version").fetchone()[0] != 1:
        db.close()
        raise Invalid("unsupported ledger version")
    return db

def config(db):
    return dict(db.execute("select * from config").fetchone())

def digest(body):
    return hashlib.sha256(body).hexdigest()

def ingest(db, vintage, mode, name, body, replace=None, *, loaded=None):
    cfg = config(db)
    stamp(vintage, cfg["releases"])
    read_csv(body, cfg, mode)
    sha = digest(body)
    with db:
        db.execute("begin immediate")
        head = db.execute("select seq,sha,mode from edition where vintage=? order by seq desc limit 1",
                          (vintage,)).fetchone()
        if head and (head["sha"], head["mode"]) == (sha, mode):
            return head["seq"], "unchanged"
        prior = head["seq"] if head else None
        if prior != replace:
            raise Invalid(f"release {vintage} conflict: current revision {prior}; inspect releases and specify --replace REV")
        when = loaded or datetime.now(timezone.utc).isoformat()
        cur = db.execute("insert into edition(vintage,mode,name,sha,loaded,previous,body) values(?,?,?,?,?,?,?)",
                         (vintage, mode, name, sha, when, prior, body))
        return cur.lastrowid, "imported"

@dataclass(frozen=True)
class Cell:
    state: str
    amount: int | None
    rev: int | None
    vintage: str
    source: str
    line: int | None

MISSING = Cell("missing", None, None, "", "", None)

def snapshot(db, cutoff, start, end, revision=None):
    cfg = config(db)
    stamp(cutoff, cfg["releases"])
    for item in (start, end):
        stamp(item, cfg["periods"])
    if start > end:
        raise Invalid("window start follows its end")
    head = db.execute("select coalesce(max(seq),0) from edition").fetchone()[0]
    revision = head if revision is None else revision
    if not 0 <= revision <= head:
        raise Invalid(f"revision must be between 0 and {head}")
    selected = db.execute("""select * from edition where seq in
        (select max(seq) from edition where vintage<=? and seq<=? group by vintage)
         order by vintage""", (cutoff, revision))
    state = {}
    for ed in selected:
        rows = read_csv(ed["body"], cfg, ed["mode"])
        ref = (ed["seq"], ed["vintage"], ed["name"])
        if ed["mode"] == "full":
            for pair, cell in state.items():
                if pair not in rows and cell.state in ("set", "null"):
                    state[pair] = Cell("omitted", None, *ref, None)
        for pair, (op, value, line) in rows.items():
            if start <= pair[1] <= end:
                state[pair] = Cell(op, value, *ref, line)
    return state

def csv_bytes(fields, rows):
    f = io.StringIO(newline="")
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(fields)
    writer.writerows(rows)
    return f.getvalue().encode("utf-8")

CELL_FIELDS = ["state", "value", "revision", "vintage", "file", "line"]

def columns(cell, scale):
    val = "" if cell.amount is None else fixed(cell.amount, scale)
    return [cell.state, val, cell.rev, cell.vintage, cell.source, cell.line]

def snapshot_bytes(state, scale):
    return csv_bytes(["key", "period", *CELL_FIELDS],
                     ([*k, *columns(v, scale)] for k, v in sorted(state.items())))

def report(db, old, new, start, end, revision=None):
    cfg = config(db)
    if old > new:
        raise Invalid("old cutoff follows new cutoff")
    if revision is None:
        revision = db.execute("select coalesce(max(seq),0) from edition").fetchone()[0]
    before = snapshot(db, old, start, end, revision)
    after = snapshot(db, new, start, end, revision)
    scale = cfg["scale"]
    total1 = sum(c.amount for c in before.values() if c.amount is not None)
    total2 = sum(c.amount for c in after.values() if c.amount is not None)
    changes = []
    check = 0
    for pair in sorted(before.keys() | after.keys()):
        a, b = before.get(pair, MISSING), after.get(pair, MISSING)
        if (a.state, a.amount) == (b.state, b.amount):
            continue
        delta = (b.amount or 0) - (a.amount or 0)
        changes.append([*pair, *columns(a, scale), *columns(b, scale), fixed(delta, scale)])
        check += delta
    if check != total2 - total1:
        raise AssertionError("contributions do not reconcile")
    summary = dict(config=cfg, old=old, new=new, start=start, end=end, revision=revision,
                   before_sum=fixed(total1, scale), after_sum=fixed(total2, scale),
                   before_numeric=sum(c.state=="set" for c in before.values()),
                   after_numeric=sum(c.state=="set" for c in after.values()),
                   difference=fixed(check, scale), changed=len(changes))
    fields = ["key", "period", *["before_" + k for k in CELL_FIELDS],
              *["after_" + k for k in CELL_FIELDS], "contribution"]
    files = {"before.csv": snapshot_bytes(before, scale), "after.csv": snapshot_bytes(after, scale),
             "contributions.csv": csv_bytes(fields, changes)}
    return summary, files
