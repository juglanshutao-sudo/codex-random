"""Offline class-conditional Wine desk. Run python cultivar.py --help."""
import argparse
from contextlib import closing
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from wine_model import digest, encode, prediction, train

SCHEMA = """
CREATE TABLE model (id TEXT PRIMARY KEY, body TEXT NOT NULL, report TEXT NOT NULL);
CREATE TABLE batches (id TEXT PRIMARY KEY, model_id TEXT NOT NULL REFERENCES model(id),
                      source TEXT NOT NULL, input_sha256 TEXT NOT NULL, filename TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE samples (batch_id TEXT REFERENCES batches(id), sample_id TEXT, row_number INTEGER NOT NULL,
                      measurements TEXT NOT NULL, prediction TEXT NOT NULL, PRIMARY KEY(batch_id,sample_id));
CREATE TABLE decisions (revision INTEGER PRIMARY KEY, batch_id TEXT, sample_id TEXT, decision TEXT NOT NULL,
                        reviewer TEXT NOT NULL, note TEXT NOT NULL, created TEXT NOT NULL,
                        FOREIGN KEY(batch_id,sample_id) REFERENCES samples(batch_id,sample_id));
"""


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def atomic_new(path, write):
    """Publish a complete new file without replacing an existing result."""
    out = Path(path)
    if out.exists():
        raise ValueError(f"destination already exists: {out}")
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        write(tmp)
        os.link(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def initialize(args):
    def write(path):
        model, report = train(args.seed, args.alpha)
        with closing(connect(path)) as db, db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO model VALUES (?,?,?)", (digest(model), encode(model), encode(report)))
    atomic_new(args.db, write)
    return f"Created {args.db}"


def get_model(db):
    row = db.execute("SELECT id,body,report FROM model").fetchone()
    if row is None:
        raise ValueError("no trained model in database")
    model = json.loads(row["body"])
    if digest(model) != row["id"]:
        raise ValueError("saved model fingerprint mismatch")
    return row["id"], model, json.loads(row["report"])


def present(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)


def nonempty(value):
    value = value.strip()
    if not value:
        raise ValueError("source, sample ID, reviewer and note must contain text")
    return value


def predict_batch(db, args, model_id, model):
    data = Path(args.csv).read_bytes()
    checksum = hashlib.sha256(data).hexdigest()
    source = nonempty(args.source)
    filename = Path(args.csv).name
    batch = digest([model_id, checksum, source, filename])
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    fields = ["sample_id", *model["features"]]
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise ValueError("CSV header must contain sample_id and the 13 unique feature names in examples/inbox.csv")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM batches WHERE id=?", (batch,)).fetchone():
            return batch
        db.execute("INSERT INTO batches VALUES (?,?,?,?,?,?)", (batch, model_id, source, checksum, filename, utc()))
        ids = set()
        for record in reader:
            line = reader.line_num
            try:
                if None in record or any(v is None for v in record.values()):
                    raise ValueError("wrong number of fields")
                sample = nonempty(record["sample_id"])
                if sample in ids:
                    raise ValueError(f"duplicate sample_id {sample!r}")
                values = [float(record[name]) for name in model["features"]]
                if not all(map(math.isfinite, values)):
                    raise ValueError("non-finite measurement")
                result = prediction(model, values)
            except (ValueError, FloatingPointError, OverflowError) as err:
                raise ValueError(f"CSV line {line}: {err}") from err
            db.execute("INSERT INTO samples VALUES (?,?,?,?,?)", (batch, sample, line, encode(values), encode(result)))
            ids.add(sample)
        if not ids:
            raise ValueError("CSV contains no data rows")
    return batch


def batch_info(db, batch):
    row = db.execute("SELECT * FROM batches WHERE id=?", (batch,)).fetchone()
    if row is None:
        raise ValueError("unknown batch ID; run 'batches' to list imports")
    return dict(row)


def record_review(db, args, model):
    if args.decision not in model["labels"] + ["defer"]:
        raise ValueError(f"choose a label from {model['labels']} or defer")
    reviewer, note = nonempty(args.reviewer), nonempty(args.note)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM samples WHERE batch_id=? AND sample_id=?", (args.batch, args.sample)).fetchone():
            raise ValueError("unknown batch/sample pair")
        cur = db.execute("INSERT INTO decisions(batch_id,sample_id,decision,reviewer,note,created) VALUES(?,?,?,?,?,?)",
                         (args.batch, args.sample, args.decision, reviewer, note, utc()))
        return f"Recorded review revision {cur.lastrowid}"


def records(db, batch, model, sample=None):
    sql = "SELECT * FROM samples WHERE batch_id=?"
    params = [batch]
    if sample is not None:
        sql += " AND sample_id=?"
        params.append(sample)
    results = []
    for row in db.execute(sql + " ORDER BY row_number", params):
        sample_id = row["sample_id"]
        history = [dict(d) for d in db.execute(
            "SELECT revision,decision,reviewer,note,created FROM decisions WHERE batch_id=? AND sample_id=? ORDER BY revision",
            (batch, sample_id))]
        results.append({"sample_id": sample_id, "csv_line": row["row_number"],
                        "measurements": dict(zip(model["features"], json.loads(row["measurements"]))),
                        "prediction": json.loads(row["prediction"]), "history": history,
                        "decision": history[-1]["decision"] if history else "unreviewed"})
    if sample is not None and not results:
        raise ValueError("unknown sample ID")
    return results


def review_queue(samples, include_resolved=False):
    """Keep source order for ties. A human decision never overwrites the saved prediction."""
    entries = []
    for sample in samples:
        current = sample["decision"]
        if current not in ("unreviewed", "defer") and not include_resolved:
            continue
        pred = sample["prediction"]
        reasons = []
        if pred["width"] == 0:
            reasons.append("empty-set")
        elif pred["width"] > 1:
            reasons.append("multiple-candidates")
        if pred["outside_train_range"]:
            reasons.append("outside-training-range")
        if current == "defer":
            reasons.append("deferred")
        if not reasons:
            reasons.append("singleton")
        entries.append({"sample_id": sample["sample_id"], "csv_line": sample["csv_line"],
                        "decision": current, "reasons": reasons, "set": pred["set"],
                        "outside_train_range": pred["outside_train_range"],
                        "latest_revision": sample["history"][-1]["revision"] if sample["history"] else None})
    priorities = {"empty-set": 0, "multiple-candidates": 1, "outside-training-range": 2,
                  "deferred": 3, "singleton": 4}
    return sorted(entries, key=lambda row: (min(priorities[r] for r in row["reasons"]), row["csv_line"]))


def run(args):
    if args.cmd == "train":
        return initialize(args)
    with closing(connect(args.db)) as db:
        model_id, model, report = get_model(db)
        if args.cmd == "report":
            if not args.rows:
                report.pop("test_rows")
            return present(report)
        if args.cmd == "predict":
            return predict_batch(db, args, model_id, model)
        if args.cmd == "batches":
            return present([dict(row) for row in db.execute("SELECT * FROM batches ORDER BY created,id")])
        if args.cmd == "review":
            return record_review(db, args, model)
        db.execute("BEGIN")
        batch = batch_info(db, args.batch)
        samples = records(db, args.batch, model, getattr(args, "sample", None))
        if args.cmd == "queue":
            return present({"batch_id": batch["id"], "model_id": model_id, "source": batch["source"],
                            "queue": review_queue(samples, args.include_resolved)})
        if args.cmd == "show":
            return present({"batch": batch, "samples": samples})
        document = {"format": "cultivar-desk/export-1", "batch": batch, "model": model,
                    "provenance": {"software_license": "MIT", "dataset": model["data"],
                                   "dataset_doi": model["dataset_doi"],
                                   "dataset_license": "https://creativecommons.org/licenses/by/4.0/",
                                   "measurement_source": batch["source"]},
                    "held_out_evaluation": report, "samples": samples}
        atomic_new(args.out, lambda p: p.write_text(present(document) + "\n", encoding="utf-8"))
        return f"Exported {len(samples)} samples to {args.out}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    commands = {}
    for name, help_text in [
        ("train", "create a database from the bundled UCI Wine data"),
        ("report", "read held-out coverage and set widths"),
        ("predict", "import a measurement CSV and print its batch ID"),
        ("batches", "list saved batch IDs and sources"), ("show", "reopen saved predictions and history"),
        ("queue", "prioritize samples needing review with explicit reasons"),
        ("review", "append a human decision to a saved sample"), ("export", "save a complete batch as new JSON"),
    ]:
        commands[name] = sub.add_parser(name, help=help_text)
        commands[name].add_argument("db", help="local SQLite desk")
    commands["train"].add_argument("--seed", type=int, default=17)
    commands["train"].add_argument("--alpha", type=float, default=0.10)
    commands["report"].add_argument("--rows", action="store_true", help="include every held-out prediction")
    commands["predict"].add_argument("csv")
    commands["predict"].add_argument("--source", required=True, help="measurement source or teaching fixture provenance")
    for name in ["show", "review", "export", "queue"]:
        commands[name].add_argument("batch")
    commands["queue"].add_argument("--include-resolved", action="store_true", help="also display resolved samples")
    commands["show"].add_argument("--sample")
    commands["review"].add_argument("sample")
    commands["review"].add_argument("decision", help="class_0, class_1, class_2, or defer")
    commands["review"].add_argument("--reviewer", required=True)
    commands["review"].add_argument("--note", required=True)
    commands["export"].add_argument("out", help="new JSON file")
    try:
        print(run(parser.parse_args()))
    except (ValueError, OSError, sqlite3.Error, csv.Error, FloatingPointError) as err:
        print(f"cultivar: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
