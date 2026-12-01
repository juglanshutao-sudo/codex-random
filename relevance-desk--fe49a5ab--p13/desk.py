"""Open an offline research desk, judge records, and replay the resulting rankings."""
import argparse
import re
import unicodedata
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from contextlib import closing
from model import contributions, feedback, fingerprint, fit, rank, title_key, vector


SCHEMA = """
CREATE TABLE meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE documents (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL,
 vector TEXT NOT NULL, tie_key TEXT NOT NULL);
CREATE TABLE events (
 revision INTEGER PRIMARY KEY, doc TEXT NOT NULL REFERENCES documents(id),
 label TEXT NOT NULL CHECK(label IN ('relevant','nonrelevant','clear')),
 note TEXT NOT NULL, time_utc TEXT NOT NULL);
PRAGMA user_version=1;
"""


def read_corpus(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        required = {"id", "title", "text", "source"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("CSV requires id,title,text,source")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("duplicate CSV headers")
        records = {}
        for row in reader:
            if None in row or any(row[field] is None for field in required):
                raise ValueError(f"malformed CSV row ending on line {reader.line_num}")
            doc, title, body, source = (row[k].strip() for k in ("id", "title", "text", "source"))
            if not doc or doc in records or not title or not source or not title_key(title + " " + body):
                raise ValueError(f"missing field, duplicate id or empty record at line {reader.line_num}")
            records[doc] = (title, body, source)
    return records


def create_session(path, corpus, query):
    if not query.strip():
        raise ValueError("enter a nonempty query")
    records = read_corpus(corpus)
    texts = {doc: title + "\n" + body for doc, (title, body, _) in records.items()}
    idf = fit(texts.values())
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        with closing(sqlite3.connect(tmp)) as db, db:
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO meta VALUES (?, ?)", [
                ("query", query), ("model", "tfidf-rocchio-v1"), ("idf", json.dumps(idf))])
            db.executemany("INSERT INTO documents VALUES (?,?,?,?,?,?)", (
                (doc, *row, json.dumps(vector(texts[doc], idf)), fingerprint(title_key(texts[doc])))
                for doc, row in records.items()))
        os.link(tmp, path)
    finally:
        tmp.unlink()
    return {"session": str(path), "records": len(records), "terms": len(idf), "query": query}


def open_session(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("unsupported desk file")
        db.execute("PRAGMA foreign_keys=ON")
        return db
    except Exception:
        db.close()
        raise


def events_at(db, revision=None):
    last = db.execute("SELECT COALESCE(MAX(revision), 0) FROM events").fetchone()[0]
    if revision is None:
        revision = last
    if not 0 <= revision <= last:
        raise ValueError(f"revision must be between 0 and {last}")
    rows = db.execute("SELECT * FROM events WHERE revision <= ? ORDER BY revision", (revision,))
    return revision, list(map(dict, rows))


def labels_after(events):
    current = {}
    for event in events:
        if event["label"] == "clear":
            current.pop(event["doc"], None)
        else:
            current[event["doc"]] = event["label"]
    return current


def record(db, doc, label, note):
    # Reserve the writer lock before reading the last decision for this ID.
    db.execute("BEGIN IMMEDIATE")
    if not db.execute("SELECT 1 FROM documents WHERE id=?", (doc,)).fetchone():
        raise ValueError(f"unknown document {doc!r}")
    previous = db.execute("SELECT label FROM events WHERE doc=? ORDER BY revision DESC LIMIT 1",
                          (doc,)).fetchone()
    if (previous[0] if previous else "clear") == label:
        raise ValueError("that decision is already current")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    row = db.execute("INSERT INTO events (doc,label,note,time_utc) VALUES (?,?,?,?)",
                     (doc, label, note, stamp))
    return {"revision": row.lastrowid, "doc": doc, "label": label, "note": note}


def excerpt(text, impacts):
    """Place a bounded window of source around the strongest contributing word."""
    normalized = unicodedata.normalize("NFKC", text)
    folded = normalized.casefold()
    best_weight = 0
    best_offset = 0
    for match in re.finditer(r"[^\W_]+", folded):
        weight = impacts.get(match.group(), 0)
        if weight > best_weight:
            best_weight, best_offset = weight, match.start()
    # Case folding may expand one source character into multiple code points.
    # Locate the corresponding character in the readable NFKC display string.
    folded_offset = 0
    anchor = 0
    for index, char in enumerate(normalized):
        folded_offset += len(char.casefold())
        if folded_offset > best_offset:
            anchor = index
            break
    start = min(max(0, len(normalized)-180), max(0, anchor-65))
    return normalized[start:start+180]


def search(db, revision, include_reviewed, limit):
    revision, events = events_at(db, revision)
    labels = labels_after(events)
    meta = dict(db.execute("SELECT name, value FROM meta"))
    records = {row["id"]: row for row in db.execute("SELECT * FROM documents")}
    vectors = {doc: json.loads(row["vector"]) for doc, row in records.items()}
    ties = {doc: row["tie_key"] for doc, row in records.items()}
    query = vector(meta["query"], json.loads(meta["idf"]))
    trained = feedback(query, vectors, labels) if labels else query
    eligible = {doc: vec for doc, vec in vectors.items() if include_reviewed or doc not in labels}
    before = {doc: i for i, (doc, _) in enumerate(rank(eligible, query, ties), 1)}
    results = []
    for pos, (doc, score) in enumerate(rank(eligible, trained, ties)[:limit], 1):
        row = records[doc]
        impacts = contributions(vectors[doc], trained)
        full = row["title"] + "\n" + row["text"]
        results.append({"rank": pos, "initial_rank": before[doc], "gain": before[doc] - pos,
                        "id": doc, "title": row["title"], "source": row["source"],
                        "label": labels.get(doc), "score": score, "excerpt": excerpt(full, impacts), "excerpt_form": "NFKC",
                        "contributions": dict(sorted(impacts.items(), key=lambda item: (-item[1], item[0])))})
    return {"query": meta["query"], "revision": revision, "eligible": len(eligible),
            "empty_query_vector": not bool(trained), "results": results}


def display(payload):
    print(f"{payload['query']}  |  revision {payload['revision']}  |  {payload['eligible']} eligible")
    if payload["empty_query_vector"]:
        print("No weighted query terms. Records are tied. Judge a source to introduce vocabulary.")
    for hit in payload["results"]:
        print(f"\n{hit['rank']:>3}. {hit['title']}  [{hit['id']}]  "
              f"{hit['score']:.4f}  initial {hit['initial_rank']}, gain {hit['gain']:+d}")
        print(f"     {hit['source']}\n     {' '.join(hit['excerpt'].split())}")
        top = list(hit["contributions"].items())[:6]
        print("     " + (", ".join(f"{word} {w:.4f}" for word, w in top) or "No shared terms"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    new = cmds.add_parser("new", help="create a new, self-contained SQLite session")
    new.add_argument("session", type=Path)
    new.add_argument("corpus")
    new.add_argument("query")
    result = cmds.add_parser("rank", help="rank unseen records and show source evidence")
    result.add_argument("session")
    result.add_argument("--at", type=int, help="replay a revision; 0 is the initial query")
    result.add_argument("--limit", type=int, default=10)
    result.add_argument("--all", action="store_true", help="include judged records")
    result.add_argument("--json", action="store_true", help="include all term contributions")
    judge = cmds.add_parser("judge", help="append a decision or correction")
    judge.add_argument("session")
    judge.add_argument("id")
    judge.add_argument("label", choices=["relevant","nonrelevant","clear"])
    judge.add_argument("--note", default="")
    logs = cmds.add_parser("history", help="show all decisions with revisions and notes")
    logs.add_argument("session")
    show = cmds.add_parser("show", help="read the complete stored source and its reference")
    show.add_argument("session")
    show.add_argument("id")
    args = parser.parse_args()
    try:
        if args.command == "new":
            data = create_session(args.session, args.corpus, args.query)
        else:
            with closing(open_session(args.session)) as db, db:
                if args.command == "rank":
                    if args.limit < 1:
                        raise ValueError("--limit must be positive")
                    db.execute("BEGIN")
                    data = search(db, args.at, args.all, args.limit)
                    if not args.json:
                        display(data)
                        return
                elif args.command == "judge":
                    data = record(db, args.id, args.label, args.note)
                elif args.command == "history":
                    data = events_at(db)[1]
                else:
                    row = db.execute("SELECT id,title,text,source FROM documents WHERE id=?",
                                     (args.id,)).fetchone()
                    if row is None:
                        raise ValueError("unknown source ID")
                    data = dict(row)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except (OSError, sqlite3.Error, csv.Error, ValueError) as exc:
        parser.exit(2, f"relevance-desk: {exc}\n")


if __name__ == "__main__":
    main()
