#!/usr/bin/env python3
"""Train, decode, review and evaluate monophonic symbolic note alignments."""
import argparse
import csv
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from alignment import BASELINE, Lattice, check, decode, fingerprint, note_key, parameters, steps, train

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def save(path, content):
    dest = Path(path)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, mode="w", encoding="utf-8") as f:
        try:
            f.write(content)
            f.flush()
            f.close()
            os.replace(f.name, dest)
        finally:
            Path(f.name).unlink(missing_ok=True)


def corpus(paths):
    records = []
    for path in paths:
        value = read(path)
        records.extend(value if isinstance(value, list) else [value])
    return records


def table(rec, result):
    lines = [f'{result["piece"]} / {result["take"]}',
             "score  pitch@beat     played  pitch@seconds   decision       posterior"]
    for row in result["rows"]:
        def display(key, side, prefix):
            idx = row[key]
            if idx is None:
                return "-", "-"
            pitch, time = rec[side][idx-1]
            return f"{prefix}{idx}", f"{pitch}@{time:g}"
        si, sn = display("score_id", "score", "s")
        pi, pn = display("performance_id", "performance", "p")
        lines.append(f'{si:<6} {sn:<14} {pi:<7} {pn:<15} {row["event"]:<14} {row["posterior"]:.3f}')
    lines.append(f'Path {result["path"]}   joint posterior {result["path_posterior"]:.4f}')
    return "\n".join(lines)


def review_text(result):
    rows = ["score_id\tperformance_id"]
    for row in result["rows"]:
        s, p = row["score_id"], row["performance_id"]
        rows.append(f'{s or "-"}\t{p or "-"}')
    return "\n".join(rows) + "\n"


def corrected(rec, ledger):
    score, perf = check(rec)
    reader = csv.reader(ledger.splitlines(), delimiter="\t")
    if next(reader, []) != ["score_id","performance_id"]:
        raise ValueError("review file needs a score_id and performance_id TSV header")
    i = j = 0
    path = []
    for line, row in enumerate(reader, 2):
        if len(row) != 2 or row == ["-","-"]:
            raise ValueError(f"invalid ledger row {line}")
        s, p = row
        if s != "-":
            i += 1
            if s != str(i):
                raise ValueError(f"line {line}: expected score_id {i}")
        if p != "-":
            j += 1
            if p != str(j):
                raise ValueError(f"line {line}: expected performance_id {j}")
        path.append("D" if p == "-" else "I" if s == "-" else "M")
    result = {**rec, "path":"".join(path)}
    check(result, True)
    return result


def evaluate(records, model):
    params = parameters(model)
    if not records:
        raise ValueError("empty evaluation corpus")
    output = []
    totals = {"learned":Counter(), "baseline":Counter()}
    for rec in records:
        score, perf = check(rec, True)
        if rec["piece"] in model["pieces"] or fingerprint(score) in model["score_sha256"]:
            raise ValueError(f'train/test overlap for {rec["piece"]}')
        lat = Lattice(rec)
        def links(path):
            return {note_key(op, i, j) for op, i, j in steps(path, lat.n, lat.m)}
        truth = links(rec["path"])
        row = {"piece":rec["piece"], "take":rec.get("take",""), "reference":rec["path"]}
        for system, weights in [("learned",params), ("baseline",BASELINE)]:
            path, _ = lat.best(lat.weights(weights))
            pred = links(path)
            counts = totals[system]
            matches = lambda rows: {(s, p) for s, p in rows if s and p}
            truth_m, pred_m = matches(truth), matches(pred)
            counts["true_pairs"] += len(truth_m & pred_m)
            counts["reference_pairs"] += len(truth_m)
            counts["predicted_pairs"] += len(pred_m)
            counts["exact_takes"] += (truth == pred)
            row[system] = {"path":path, "wrong_links":len(pred-truth), "missed_links":len(truth-pred)}
        output.append(row)
    for counts in totals.values():
        denom = counts["predicted_pairs"] + counts["reference_pairs"]
        counts["pair_f1"] = 2*counts["true_pairs"]/denom if denom else 1.
    return {"takes":len(records), "summary":totals, "by_take":output}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    tr = subs.add_parser("train", help="fit a model from labeled take objects or arrays")
    tr.add_argument("corpora", nargs="+")
    tr.add_argument("-o", "--output", required=True)
    tr.add_argument("--epochs", type=int, default=80)
    al = subs.add_parser("align", help="align one take and print a note-by-note report")
    al.add_argument("take")
    al.add_argument("--model", required=True)
    al.add_argument("--json", action="store_true")
    al.add_argument("--review", help="write an editable two-column ledger")
    co = subs.add_parser("correct", help="attach a reviewed TSV alignment to a take")
    co.add_argument("take")
    co.add_argument("ledger")
    co.add_argument("-o", "--output", required=True)
    ev = subs.add_parser("evaluate", help="compare held-out labeled takes to fixed edit costs")
    ev.add_argument("corpus")
    ev.add_argument("--model", required=True)
    subs.add_parser("demo", help="decode the rehearsal with the bundled fitted model")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "train":
            obj = train(corpus(args.corpora), args.epochs)
            save(args.output, dump(obj))
            print(f'Fitted {obj["takes"]} takes across {len(obj["pieces"])} pieces → {args.output}')
        elif args.cmd in ("align", "demo"):
            demo = args.cmd == "demo"
            rec = read(HERE / "examples/rehearsal.json" if demo else args.take)
            model = read(HERE / "examples/model.json" if demo else args.model)
            result = decode(rec, parameters(model))
            if not demo and args.review:
                save(args.review, review_text(result))
            print(dump(result).rstrip() if not demo and args.json else table(rec, result))
        elif args.cmd == "correct":
            ledger = Path(args.ledger).read_text(encoding="utf-8")
            save(args.output, dump(corrected(read(args.take), ledger)))
        else:
            print(dump(evaluate(corpus([args.corpus]), read(args.model))).rstrip())
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.exit(2, f"score-step: {exc}\n")


if __name__ == "__main__":
    main()
