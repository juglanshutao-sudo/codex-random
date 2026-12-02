#!/usr/bin/env python3
"""Tag Loom · auditable offline text routing."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import uuid

from diagnostics import grouped_diagnostics
from model import DEFAULTS, VERSION, Router, canonical, digest, normal


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def read_rows(path, labeled):
    rows = []
    ids, texts = set(), set()
    with open(path, encoding="utf-8") as source:
        for line, raw in enumerate(source, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
                fields = ["id", "text", "source", "group"] + (["label"] if labeled else [])
                if not isinstance(row, dict) or any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields):
                    raise ValueError("required nonempty strings: " + ", ".join(fields))
                if row.get("label") == "__review__":
                    raise ValueError("__review__ is reserved")
                if not labeled and "label" in row:
                    raise ValueError("inbox must contain unlabeled documents")
                if row["id"] in ids or normal(row["text"]) in texts:
                    raise ValueError("duplicate ID or normalized document body")
                ids.add(row["id"])
                texts.add(normal(row["text"]))
                rows.append(row)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path}:{line}: {exc}") from exc
    if not rows:
        raise ValueError(f"{path}: no documents")
    return rows


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def train(args):
    rows = sorted(read_rows(args.input, True), key=lambda r: r["id"])
    router = Router(rows)
    policy = {k: getattr(args, k) for k in DEFAULTS}
    if (policy["min_known"] < 1 or not 0 <= policy["min_coverage"] <= 1
            or not math.isfinite(policy["min_margin"]) or policy["min_margin"] < 0):
        raise ValueError("invalid routing thresholds")
    meta = {"engine": VERSION, "policy": policy, "training_digest": digest(rows)}
    meta["model_id"] = digest(meta)
    dest = Path(args.store)
    tmp = dest.with_name(f".{dest.name}.{uuid.uuid4().hex}.tmp")
    try:
        with closing(sqlite3.connect(tmp)) as db, db:
            db.executescript("""
                CREATE TABLE meta(body TEXT NOT NULL);
                CREATE TABLE seed(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE cases(id TEXT PRIMARY KEY, text_key TEXT UNIQUE NOT NULL,
                                   body TEXT NOT NULL, prediction TEXT NOT NULL, received TEXT NOT NULL);
                CREATE TABLE reviews(id TEXT NOT NULL REFERENCES cases(id), revision INTEGER NOT NULL,
                                     label TEXT, reason TEXT NOT NULL, actor TEXT NOT NULL, stamp TEXT NOT NULL,
                                     PRIMARY KEY(id, revision));
            """)
            db.execute("INSERT INTO meta VALUES (?)", (canonical(meta),))
            db.executemany("INSERT INTO seed VALUES (?, ?)", [(r["id"], canonical(r)) for r in rows])
        # Publish a fully closed snapshot; a concurrent creator or existing DB wins.
        os.link(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)
    return {**meta, "labels": router.labels, "documents": len(rows), "vocabulary": len(router.vocab),
            "learned_documents": sum(router.learned_by_label.values()), "audit_only_ids": router.audit_only_ids}


def snapshot(db):
    meta = json.loads(db.execute("SELECT body FROM meta").fetchone()[0])
    if meta["engine"] != VERSION:
        raise ValueError("unsupported model engine")
    return meta, [json.loads(r[0]) for r in db.execute("SELECT body FROM seed ORDER BY id")]


def no_overlap(seed, rows, check_group=False):
    for field in (["id", "text", "group"] if check_group else ["id", "text"]):
        transform = normal if field == "text" else str
        previous = {transform(r[field]) for r in seed}
        for row in rows:
            if transform(row[field]) in previous:
                raise ValueError(f'{row["id"]}: {field} overlaps training data')


def route(db, args, meta, seed):
    rows = read_rows(args.input, False)
    no_overlap(seed, rows)
    router = Router(seed)
    results = []
    with db:
        db.execute("BEGIN IMMEDIATE")
        for r in rows:
            body = canonical(r)
            prior = db.execute("SELECT body, prediction FROM cases WHERE id=?", (r["id"],)).fetchone()
            if prior:
                if prior["body"] != body:
                    raise ValueError(f'{r["id"]}: changed document conflicts with previous import')
                forecast = json.loads(prior["prediction"])
            else:
                forecast = router.predict(r["text"], meta["policy"])
                db.execute("INSERT INTO cases VALUES (?,?,?,?,?)", (r["id"], digest(normal(r["text"])),
                           body, canonical(forecast), now()))
            results.append({"id":r["id"], "proposal":forecast["proposal"], "reasons":forecast["reasons"]})
    return {"model_id":meta["model_id"], "documents":results}


def show(db, key, meta):
    row = db.execute("SELECT * FROM cases WHERE id=?", (key,)).fetchone()
    if row is None:
        raise ValueError(f"unknown document {key}")
    history = [dict(r) for r in db.execute("SELECT revision,label,reason,actor,stamp FROM reviews WHERE id=? ORDER BY revision", (key,))]
    prediction = json.loads(row["prediction"])
    if not history:
        training_use = "pending"
    elif history[-1]["label"] is None:
        training_use = "excluded"
    elif prediction["terms"] == 0:
        training_use = "audit_only_no_terms"
    else:
        training_use = "learnable"
    return {"document":json.loads(row["body"]), "prediction":prediction, "training_use":training_use,
            "model_id":meta["model_id"], "received":row["received"], "history":history,
            "revision":len(history)}


def review(db, args, meta, seed):
    if not args.actor.strip() or not args.reason.strip():
        raise ValueError("supply reviewer alias and rationale")
    if args.label is not None and args.label not in {r["label"] for r in seed}:
        raise ValueError("review label must be one of the model labels")
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = show(db, args.id, meta)
        if args.at != existing["revision"]:
            raise ValueError(f'stale review: current revision {existing["revision"]}')
        db.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?)",
                   (args.id, args.at+1, args.label, args.reason, args.actor, now()))
        return show(db, args.id, meta)


def cases(db, meta):
    for r in db.execute("SELECT id FROM cases ORDER BY id"):
        yield show(db, r[0], meta)


def queue(db, meta, include_all):
    view = []
    for case in cases(db, meta):
        if not include_all and case["revision"]:
            continue
        p, doc = case["prediction"], case["document"]
        hist = case["history"]
        state = ("excluded" if hist[-1]["label"] is None else "reviewed") if hist else "pending"
        view.append({"id":doc["id"], "source":doc["source"], "proposal":p["proposal"], "state":state,
                     "revision":case["revision"], "training_use":case["training_use"], "final":hist[-1]["label"] if hist else None,
                     "reasons":p["reasons"], "margin":p["margin"]})
    return sorted(view, key=lambda r: (r["proposal"] is not None, r["margin"], r["id"]))


def export(db, args, meta, seed):
    # One read transaction gives one coherent journal view across all cases.
    if args.kind == "audit":
        rows = list(cases(db, meta))
    else:
        rows = list(seed)
        for case in cases(db, meta):
            if case["history"] and case["history"][-1]["label"] is not None:
                rows.append({**case["document"], "label":case["history"][-1]["label"],
                             "tag_loom_review":{"model_id":meta["model_id"], "prediction":case["prediction"],
                                                "history":case["history"], "training_use":case["training_use"]}})
    return rows


def evaluate(args, meta, seed):
    rows = read_rows(args.input, True)
    no_overlap(seed, rows, check_group=True)
    router = Router(seed)
    counts = router.learned_by_label
    baseline = min(counts, key=lambda k:(-counts[k],k))
    matrix = {label: {col:0 for col in [*router.labels, "__review__"]} for label in router.labels}
    correct, covered, raw_correct, baseline_correct = 0,0,0,0
    details = []
    for r in rows:
        if r["label"] not in matrix:
            raise ValueError(f'{r["id"]}: unknown holdout label')
        p = router.predict(r["text"], meta["policy"])
        gold = r["label"]
        matrix[gold][p["proposal"] or "__review__"] += 1
        covered += p["proposal"] is not None
        correct += p["proposal"] == gold
        raw_correct += p["candidate"] == gold
        baseline_correct += gold == baseline
        details.append({"id":r["id"], "gold":gold, "proposal":p["proposal"], "reasons":p["reasons"]})
    return {"model_id":meta["model_id"], "holdout_digest":digest(rows), "documents":len(rows),
            "groups":len({r["group"] for r in rows}), "proposed":covered, "correct_proposals":correct,
            "coverage":covered/len(rows), "accuracy_among_proposals":correct/covered if covered else None,
            "forced_top1_accuracy":raw_correct/len(rows), "majority_baseline":baseline,
            "majority_accuracy":baseline_correct/len(rows), "matrix":matrix, "details":details}


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("store", help="path to a local SQLite workspace")
    commands = p.add_subparsers(dest="command", required=True)
    child = commands.add_parser("train", help="create a new workspace from labeled JSONL")
    child.add_argument("input")
    for k, default in DEFAULTS.items():
        child.add_argument("--" + k.replace("_","-"), type=type(default), default=default)
    for cmd, description in [("route","import and score unlabeled JSONL"), ("evaluate","score a group-disjoint labeled holdout")]:
        child = commands.add_parser(cmd, help=description)
        child.add_argument("input")
    child = commands.add_parser("diagnose", help="compare margin policies on source groups within the training snapshot")
    child.add_argument("--margins", type=float, nargs="+", default=[0.0, 4.0],
                       help="additional minimum margins to compare alongside the active margin")
    child = commands.add_parser("queue", help="triage pending items, abstentions first")
    child.add_argument("--all", action="store_true")
    child = commands.add_parser("show", help="inspect original text, proposal and entire audit trail")
    child.add_argument("id")
    child = commands.add_parser("review", help="append or supersede a human decision")
    child.add_argument("id")
    choice = child.add_mutually_exclusive_group(required=True)
    choice.add_argument("--label")
    choice.add_argument("--exclude", action="store_true", help="outside the routing taxonomy")
    child.add_argument("--at", type=int, required=True, help="revision read from show; starts at 0")
    child.add_argument("--actor", required=True, help="reviewer alias")
    child.add_argument("--reason", required=True)
    child = commands.add_parser("export", help="write auditable JSONL to standard output")
    child.add_argument("kind", choices=["audit","training"])
    return p


def main():
    args = parser().parse_args()
    if args.command == "train":
        result = train(args)
    else:
        with closing(connect(args.store)) as db:
            if args.command in {"export","queue","show","evaluate","diagnose"}:
                db.execute("BEGIN")
            meta, seed = snapshot(db)
            if args.command == "route":
                result = route(db, args, meta, seed)
            elif args.command == "review":
                result = review(db, args, meta, seed)
            elif args.command == "diagnose":
                result = grouped_diagnostics(seed, meta, args.margins)
            elif args.command == "queue":
                result = queue(db, meta, args.all)
            elif args.command == "show":
                result = show(db, args.id, meta)
            elif args.command == "export":
                for row in export(db, args, meta, seed):
                    print(canonical(row))
                return
            else:
                result = evaluate(args, meta, seed)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as error:
        sys.exit(f"Tag Loom: {error}")
