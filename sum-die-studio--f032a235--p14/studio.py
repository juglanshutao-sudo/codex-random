#!/usr/bin/env python3
"""Fit, query, revise and evaluate an IID die from summed rolls."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from die import FAIR, MAX_ROLLS, PRIOR_COUNT, explain, fit, tables

FIELDS = ["id", "rolls", "total"]
SCHEMA = "sum-die/1"


def validate_rolls(n, total=None):
    if not 1 <= n <= MAX_ROLLS:
        raise ValueError(f"rolls must be 1..{MAX_ROLLS}")
    if total is not None and not n <= total <= 6 * n:
        raise ValueError(f"total must be {n}..{6*n} for {n} rolls")


def read_records(path):
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError("expected CSV header id,rolls,total")
        for fields in reader:
            try:
                if len(fields) != 3:
                    raise ValueError("expected three columns")
                key, raw_n, raw_s = fields
                if not key.strip() or key in seen:
                    raise ValueError("missing or duplicate record ID")
                n, s = int(raw_n), int(raw_s)
                validate_rolls(n, s)
            except ValueError as error:
                raise ValueError(f"{path} line {reader.line_num}: {error}") from error
            rows.append((key, n, s))
            seen.add(key)
    if not rows:
        raise ValueError("empty record set")
    return rows


def records_csv(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return out.getvalue()


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def json_text(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def atomic_write(path, content, source=None):
    if source is not None and (source.resolve() == path.resolve() or
                               (path.exists() and source.samefile(path))):
        raise ValueError("choose an output different from the input")
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def model_for(rows):
    result = fit(rows)
    result.update(schema=SCHEMA, pseudo_count_per_face=PRIOR_COUNT,
                  training_records=len(rows), training_sha256=digest(records_csv(rows)),
                  training_id_hashes=[digest(k) for k, _, _ in rows])
    return result


def load_model(path):
    model = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(model, dict) or model.get("schema") != SCHEMA:
        raise ValueError("unknown model schema")
    p = model.get("p")
    if (not isinstance(p, list) or len(p) != 6 or
        any(type(x) not in (int, float) or not 0 < x <= 1 for x in p) or
        not math.isclose(sum(p), 1, rel_tol=0, abs_tol=1e-12)):
        raise ValueError("expected six positive normalized face probabilities")
    ids = model.get("training_id_hashes")
    if (not isinstance(ids, list) or not ids or
        any(not isinstance(x, str) or len(x) != 64 or
            any(c not in "0123456789abcdef" for c in x) for x in ids) or
        len(ids) != model.get("training_records") or len(set(ids)) != len(ids)):
        raise ValueError("invalid training record IDs in model")
    return model


def nll(p, rows):
    grid = tables(p, max(n for _, n, _ in rows))
    return -math.fsum(grid[n][s] for _, n, s in rows) / len(rows)


def summary(model):
    return {k: model[k] for k in ("p", "training_sha256", "training_records",
                                  "selected", "runs", "compatible_records_per_face")}


def run(args):
    if args.command == "bootstrap":
        from resample import bootstrap
        validate_rolls(args.rolls, args.total)
        return bootstrap(read_records(args.csv), args.rolls, args.total, args.repeats, args.seed)
    if args.command == "modes":
        from diagnostics import modes
        validate_rolls(args.rolls)
        return modes(read_records(args.csv), args.rolls)
    if args.command == "train":
        rows = read_records(args.csv)
        model = model_for(rows)
        if args.diagnose_rolls is not None:
            from diagnostics import modes
            validate_rolls(args.diagnose_rolls)
            model["diagnostics"] = modes(rows, args.diagnose_rolls, model)
        atomic_write(args.output, json_text(model), args.csv)
        result = summary(model)
        if "diagnostics" in model:
            result["diagnostics"] = model["diagnostics"]
        return result
    if args.command == "revise":
        rows = read_records(args.csv)
        index = next((i for i, row in enumerate(rows) if row[0] == args.id), None)
        if index is None:
            raise ValueError(f"unknown record ID {args.id!r}")
        key, n, old = rows[index]
        validate_rolls(n, args.total)
        rows[index] = (key, n, args.total)
        atomic_write(args.output, records_csv(rows), args.csv)
        return dict(id=key, rolls=n, old_total=old, new_total=args.total)
    model = load_model(args.model)
    p = model["p"]
    if args.command == "predict":
        validate_rolls(args.rolls)
        dist = tables(p, args.rolls)[args.rolls]
        return dict(rolls=args.rolls, outcomes=[
            dict(total=s, probability=math.exp(dist[s]), log_probability=dist[s])
            for s in range(args.rolls, 6 * args.rolls + 1)])
    rows = read_records(args.csv)
    if args.command == "explain":
        for key, n, s in rows:
            if key == args.id:
                return dict(id=key, **explain(p, n, s))
        raise ValueError(f"unknown record ID {args.id!r}")
    known = set(model["training_id_hashes"])
    overlap = [key for key, _, _ in rows if digest(key) in known]
    if overlap:
        raise ValueError(f"holdout overlaps training ID {overlap[0]!r}")
    fitted, uniform = nll(p, rows), nll(FAIR, rows)
    return dict(records=len(rows), nll_nats_per_record=fitted, fair_nll=uniform,
                gain_over_fair=uniform-fitted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="command")
    train = sub.add_parser("train", help="fit from per-round totals, save model JSON")
    train.add_argument("csv", type=Path)
    train.add_argument("output", type=Path)
    train.add_argument("--diagnose-rolls", type=int, metavar="N")
    mode = sub.add_parser("modes", help="compare near-best fits on every sum for N new rolls")
    mode.add_argument("csv", type=Path)
    mode.add_argument("rolls", type=int)
    boot = sub.add_parser("bootstrap", help="resample complete rounds within each roll count, then refit")
    boot.add_argument("csv", type=Path)
    boot.add_argument("rolls", type=int)
    boot.add_argument("total", type=int)
    boot.add_argument("--repeats", type=int, default=40)
    boot.add_argument("--seed", type=int, default=42)
    rev = sub.add_parser("revise", help="copy CSV while correcting one observed total")
    rev.add_argument("csv", type=Path)
    rev.add_argument("id")
    rev.add_argument("total", type=int)
    rev.add_argument("output", type=Path)
    pred = sub.add_parser("predict", help="predict every sum for a new round")
    pred.add_argument("model", type=Path)
    pred.add_argument("rolls", type=int)
    exp = sub.add_parser("explain", help="conditional count marginals for one CSV record")
    exp.add_argument("model", type=Path)
    exp.add_argument("csv", type=Path)
    exp.add_argument("id")
    score = sub.add_parser("score", help="compare fitted and fair die on held-out IDs")
    score.add_argument("model", type=Path)
    score.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        print(json_text(run(args)), end="")
    except (ValueError, OSError, csv.Error, ArithmeticError) as error:
        parser.exit(2, f"sum-die: {error}\n")


if __name__ == "__main__":
    main()
