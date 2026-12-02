#!/usr/bin/env python3
"""Train, inspect and review a well-grouped facies classification tree."""
import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

from tree import ABSTAIN, Sample, fit, leaves, metrics, predict, prune, validate_model


HERE = Path(__file__).resolve().parent
WELL, DEPTH, TARGET = "Well Name", "Depth", "Facies"
DEFAULTS = ["GR", "RHOB", "NPHI", "DTC", "RDEP"]
MISSING = {"", "na", "nan", "null", "n/a"}


def canonical(well, depth):
    if not isinstance(well, str) or not well.strip():
        raise ValueError("well name is empty")
    try:
        value = Decimal(str(depth))
    except InvalidOperation as exc:
        raise ValueError(f"invalid depth {depth!r}") from exc
    if not value.is_finite():
        raise ValueError(f"invalid depth {depth!r}")
    return well.strip().casefold(), value


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not required <= set(fields):
            raise ValueError(f"{path}: duplicate header or missing required columns {sorted(required-set(fields))}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: row width differs from header")
            yield reader.line_num, row


def read_logs(path, names, labeled):
    result, seen = [], set()
    for line, row in read_csv(path, {WELL,DEPTH,TARGET} if labeled else {WELL,DEPTH}):
        try:
            well, depth = row[WELL].strip(), row[DEPTH].strip()
            key = canonical(well, depth)
            if key in seen:
                raise ValueError("duplicate well/depth")
            seen.add(key)
            values = []
            for name in names:
                text = row.get(name, "").strip()
                value = None if text.casefold() in MISSING else float(text)
                if value is not None and not math.isfinite(value):
                    raise ValueError(f"non-finite {name}")
                values.append(value)
            label = row.get(TARGET, "").strip() if labeled else ""
            if labeled and (not label or label == ABSTAIN):
                raise ValueError("missing or reserved facies label")
            result.append(Sample(well, depth, label, tuple(values)))
        except ValueError as exc:
            raise ValueError(f"{path}:{line}: {exc}") from exc
    if not result:
        raise ValueError(f"{path}: no sample rows")
    return result


def partition(rows, split):
    if not isinstance(split, dict) or set(split) != {"train", "validation", "test"}:
        raise ValueError("split needs train, validation and test arrays")
    roles = {}
    for role, wells in split.items():
        if not isinstance(wells, list) or not wells:
            raise ValueError(f"empty or invalid {role} well list")
        for name in wells:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("empty or invalid well name in split")
            key = name.strip().casefold()
            if key in roles:
                raise ValueError(f"duplicate or overlapping well {name!r}")
            roles[key] = role
    actual = {r.well.casefold() for r in rows}
    if actual != set(roles):
        raise ValueError(f"CSV/manifest well mismatch: {sorted(actual ^ set(roles))}")
    return {role:[r for r in rows if roles[r.well.casefold()] == role] for role in split}


def evaluate(model, rows):
    return metrics([r.label for r in rows], [predict(model, r)["predicted"] for r in rows])


def dumps(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def train(args):
    features = args.features
    if (len(features) != len(set(n.casefold() for n in features))
            or any(not n.strip() or n.casefold() in {WELL.casefold(), DEPTH.casefold(), TARGET.casefold()}
                   for n in features)):
        raise ValueError("features must be distinct log names; well, depth and target are reserved")
    if not 1 <= args.depth <= 30 or args.min_leaf < 1:
        raise ValueError("depth must be in 1..30 and min-leaf positive")
    if args.out.exists():
        raise ValueError(f"output directory already exists: {args.out}")
    rows = read_logs(args.logs, features, True)
    split = json.loads(args.split.read_text(encoding="utf-8"))
    groups = partition(rows, split)
    model = fit(groups["train"], features, args.depth, args.min_leaf)
    if any(not any(v is not None for v in r.values) for r in groups["train"]):
        raise ValueError("training sample has no observed logs")
    held = groups["test"]
    validation = groups["validation"]
    if not any(any(m is not None and x is not None for m,x in zip(model["medians"],r.values)) for r in validation):
        raise ValueError("validation wells have no observed training-active logs")
    # Capture unpruned tree before validation. Score held-out wells only after freezing the pruned model.
    from copy import deepcopy
    unpruned = deepcopy(model)
    audit = prune(model, validation)
    validate_model(model)
    truth = [r.label for r in held]
    common = model["tree"]["prediction"]
    baseline = metrics(truth, [common] * len(held))
    report = {"protocol":{"well_split":split, "max_depth":args.depth, "min_leaf":args.min_leaf},
              "rows":{g:dict(sorted(Counter(r.well for r in part).items())) for g,part in groups.items()},
              "missing":{g:{f:sum(r.values[i] is None for r in part)
                            for i,f in enumerate(features)} for g,part in groups.items()},
              "input_sha256":hashlib.sha256(args.logs.read_bytes()).hexdigest(),
              "leaves":{"grown":leaves(unpruned["tree"]), "pruned":leaves(model["tree"])},
              "validation":{"grown":evaluate(unpruned,validation), "pruned":evaluate(model,validation)},
              "test":{"training_majority":baseline, "grown":evaluate(unpruned,held), "pruned":evaluate(model,held)},
              "baseline_label":common, "pruning":audit}
    report["test_by_well"] = {}
    for well in split["test"]:
        part = [r for r in held if r.well.casefold()==well.strip().casefold()]
        report["test_by_well"][well] = {"pruned":evaluate(model,part),
            "training_majority":metrics([r.label for r in part],[common] * len(part))}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=args.out.parent))
    try:
        (temp / "model.json").write_text(dumps(model), encoding="utf-8")
        (temp / "metrics.json").write_text(dumps(report), encoding="utf-8")
        temp.rename(args.out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print(f"{len(rows)} samples; {report['leaves']['grown']} -> {report['leaves']['pruned']} leaves")
    for key, score in report["test"].items():
        print(f"{key:18}  {score['correct']}/{score['samples']}  accuracy {score['accuracy']:.4f}  macro-F1 {score['macro_f1']:.4f}")


def model_file(path):
    raw = path.read_bytes()
    return validate_model(json.loads(raw)), hashlib.sha256(raw).hexdigest()


def inference(args):
    model, digest = model_file(args.model)
    rows = read_logs(args.logs, model["features"], False)
    for r in rows:
        record = predict(model, r)
        record["model_sha256"] = digest
        print(json.dumps(record, ensure_ascii=False))


def inspect_tree(args):
    model, digest = model_file(args.model)
    print(f"Model {digest}")
    print("Training medians", dict(zip(model["features"], model["medians"])))
    def show(node, name):
        desc = f"{name:<16}  n={sum(node['counts'].values()):<5}  vote={node['prediction']}"
        if "feature" in node:
            print(f"{desc}  {model['features'][node['feature']]} <= {node['threshold']:.10g} -> L, else R")
            show(node["left"], name + "L")
            show(node["right"], name + "R")
        else:
            print(f"{desc}  leaf {node['counts']}")
    show(model["tree"], "root")


def correct(args):
    predictions = {}
    with args.predictions.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            r = json.loads(line)
            if not isinstance(r, dict) or not {"well","depth","predicted","model_sha256","path","status"} <= set(r):
                raise ValueError(f"invalid prediction at line {line_no}")
            key = canonical(r["well"],r["depth"])
            if key in predictions or "interpretation" in r:
                raise ValueError("expected original predictions with unique well/depth")
            r.update(interpretation=r["predicted"], review_note=None)
            predictions[key] = r
    if not predictions:
        raise ValueError("no predictions supplied")
    done = set()
    for line, edit in read_csv(args.edits,{WELL,DEPTH,"Expected","Corrected","Reason","Model SHA256"}):
        key = canonical(edit[WELL],edit[DEPTH])
        if key not in predictions or key in done:
            raise ValueError(f"review line {line}: unknown or duplicate well/depth")
        r = predictions[key]
        if edit["Expected"] != (r["predicted"] or "") or edit["Model SHA256"] != r["model_sha256"]:
            raise ValueError(f"review line {line}: stale prediction or model")
        if not edit["Corrected"].strip() or not edit["Reason"].strip():
            raise ValueError(f"review line {line}: corrected class and reason required")
        r.update(interpretation=edit["Corrected"].strip(), review_note=edit["Reason"].strip())
        done.add(key)
    for r in predictions.values():
        print(json.dumps(r, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("train", help="fit and prune by whole wells; write model.json and metrics.json")
    p.add_argument("logs", type=Path)
    p.add_argument("--split", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path, help="new run directory")
    p.add_argument("--features", nargs="+", default=DEFAULTS)
    p.add_argument("--depth", type=int, default=8)
    p.add_argument("--min-leaf", type=int, default=10)
    p.set_defaults(run=train)
    p = sub.add_parser("predict", help="export JSON Lines predictions and traversed thresholds")
    p.add_argument("model", type=Path)
    p.add_argument("logs", type=Path)
    p.set_defaults(run=inference)
    p = sub.add_parser("inspect", help="read all retained splits and the training support at each leaf")
    p.add_argument("model", type=Path)
    p.set_defaults(run=inspect_tree)
    p = sub.add_parser("correct", help="apply expert corrections to an exported prediction set")
    p.add_argument("predictions", type=Path)
    p.add_argument("edits", type=Path)
    p.set_defaults(run=correct)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, csv.Error, RecursionError, OverflowError) as exc:
        parser.exit(2, f"facies: {exc}\n")


if __name__ == "__main__":
    main()
