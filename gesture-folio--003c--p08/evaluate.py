"""Reproduce the preregistered UW XML writer-group and open-set evaluation."""
import argparse
from collections import Counter, defaultdict
import hashlib
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree
import zipfile

from folio import load_model, save_model
from recognizer import distance, normalize, recognize, train

SHA256 = "c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6"
KNOWN = frozenset(("arrow", "caret", "check", "circle", "rectangle", "triangle", "v", "x"))
OPEN_SET = frozenset(("delete_mark", "left_curly_brace", "left_sq_bracket", "pigtail",
                      "question_mark", "right_curly_brace", "right_sq_bracket", "star"))
LABELS = KNOWN | OPEN_SET
SPEEDS = ("fast", "medium", "slow")
TRIALS = tuple(f"{number:02}" for number in range(1, 11))
TRAIN_WRITERS = ("02", "03", "04", "05", "06", "07")
HELD_WRITERS = ("08", "09", "10", "11")
WRITERS = ("01",) + TRAIN_WRITERS + HELD_WRITERS
TRAIN_CELLS = frozenset(product(TRAIN_WRITERS, SPEEDS, KNOWN, ("01",)))
HELD_CELLS = frozenset(product(HELD_WRITERS, SPEEDS, LABELS, TRIALS))
REQUIRED = TRAIN_CELLS | HELD_CELLS
RECORDING = re.compile(r"xml_logs/s([0-9]{2})/([a-z]+)/([a-z_]+)([0-9]{2})\.xml")
METRICS = ("known_correct","known_wrong","known_review","unknown_accept","unknown_review")


def _inventory(archive):
    members = {}
    duplicates, unexpected = [], []
    for info in archive.infolist():
        name = info.filename
        if not name.startswith("xml_logs/") or not name.lower().endswith(".xml"):
            continue
        # XML directly under xml_logs can be documentation. An XML member
        # under a writer folder or in a writer/speed slot is a recording claim.
        parts = name.split("/")
        if len(parts) != 4 and not re.fullmatch(r"s[0-9]+", parts[1], re.IGNORECASE):
            continue
        match = RECORDING.fullmatch(name)
        if match:
            cell = match.groups()
            if cell in REQUIRED:
                if cell in members:
                    duplicates.append(name)
                else:
                    members[cell] = info
                continue
            writer, speed, label, trial = cell
            if writer in WRITERS and speed in SPEEDS and label in LABELS and trial in TRIALS:
                continue  # pilot or an intentionally unselected training observation
        unexpected.append(name)

    problems = []
    missing = REQUIRED.difference(members)
    if missing:
        writer, speed, label, trial = min(missing)
        problems.append(f"missing {len(missing)} (e.g. xml_logs/s{writer}/{speed}/{label}{trial}.xml)")
    if duplicates:
        problems.append(f"duplicate {len(duplicates)} extra selected entries (e.g. {min(duplicates)})")
    if unexpected:
        problems.append(f"unexpected {len(unexpected)} recording entries (e.g. {min(unexpected)})")
    if problems:
        raise ValueError("protocol cells: " + ", ".join(problems))
    return members


def dataset(path):
    contents = path.read_bytes()
    digest = hashlib.sha256(contents).hexdigest()
    if digest != SHA256:
        raise ValueError(f"expected original archive SHA256 {SHA256}, got {digest}")
    training, testing = [], []
    with zipfile.ZipFile(BytesIO(contents)) as archive:
        members = _inventory(archive)
        for cell, info in sorted(members.items(), key=lambda item: item[1].filename):
            writer, speed, label, trial = cell
            root = ElementTree.fromstring(archive.read(info))
            if (int(root.get("Subject", "-1")) != int(writer) or root.get("Speed") != speed
                    or int(root.get("Number", "-1")) != int(trial)):
                raise ValueError(f"file/metadata mismatch: {info.filename}")
            points = [[int(p.get("X")), int(p.get("Y"))] for p in root.findall("Point")]
            row = {"id": info.filename, "writer": writer, "label": label, "points": points}
            (training if cell in TRAIN_CELLS else testing).append(row)
    return training, testing


def protocol_summary(training, testing):
    """Count exact ordered raw-coordinate matches without changing either split."""
    train_counts = Counter(tuple(map(tuple, row["points"])) for row in training)
    matched = Counter()
    for row in testing:
        points = tuple(map(tuple, row["points"]))
        if points in train_counts:
            matched[points] += 1
    known = sum(row["label"] in KNOWN for row in testing)
    return {
        "training_cells": len(training),
        "held_out_cells": len(testing),
        "known_held_out_cells": known,
        "unknown_held_out_cells": len(testing) - known,
        "raw_coordinate_overlap": {
            "shared_sequences": len(matched),
            "training_records": sum(train_counts[points] for points in matched),
            "held_out_records": sum(matched.values()),
            "cross_split_pairs": sum(train_counts[points] * n for points, n in matched.items()),
        },
    }


def outcome(truth,prediction):
    if truth not in KNOWN:
        return "unknown_review" if prediction is None else "unknown_accept"
    if prediction is None:
        return "known_review"
    return "known_correct" if prediction == truth else "known_wrong"


def counts(counter):
    return {key:counter[key] for key in METRICS}


def evaluate(path):
    training,testing = dataset(path)
    with tempfile.TemporaryDirectory() as temp:
        modelpath = Path(temp)/"model.json"
        save_model(train(training),modelpath)
        model,model_sha = load_model(modelpath)
    first = {}
    for row in training:
        if row["label"] not in first:
            first[row["label"]] = normalize(row["points"])
    methods = defaultdict(Counter)
    per_writer, per_class, false_unknown = defaultdict(Counter),defaultdict(Counter),Counter()
    for row in testing:
        truth = row["label"]
        raw = row["points"]
        stroke = normalize(raw)
        single = min(first,key=lambda k:distance(stroke,first[k]))
        prediction = recognize(model,raw)
        forced = prediction["ranking"][0]["label"]
        for method,chosen in [("first_template_forced",single),("same_templates_forced",forced),
                              ("folio_with_review",prediction["label"])]:
            metric = outcome(truth,chosen)
            methods[method][metric] += 1
        metric = outcome(truth,prediction["label"])
        per_writer[row["writer"]][metric] += 1
        per_class[truth][metric] += 1
        if metric == "unknown_accept":
            false_unknown[f"{truth} -> {forced}"] += 1
    return {
        "dataset_sha256":SHA256,"model_sha256":model_sha,"training":len(training),
        "training_writers":sorted({r["writer"] for r in training}),"testing":len(testing),
        "test_writers":sorted(per_writer),"known_labels":sorted(KNOWN),
        "methods":{k:counts(v) for k,v in methods.items()},
        "per_writer":{k:counts(v) for k,v in sorted(per_writer.items())},
        "per_true_class":{k:dict(sorted(v.items())) for k,v in sorted(per_class.items())},
        "unknown_false_accepts":dict(false_unknown.most_common()),
        "class_limits":{k:round(v["limit"],6) for k,v in model["classes"].items()},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path, help="local original XML ZIP")
    p.add_argument("--check-protocol", action="store_true",
                   help="validate the fixed split and count exact raw-coordinate overlaps without scoring")
    args = p.parse_args()
    try:
        result = protocol_summary(*dataset(args.archive)) if args.check_protocol else evaluate(args.archive)
    except (OSError, ValueError, zipfile.BadZipFile, ElementTree.ParseError) as exc:
        p.exit(2, f"evaluate: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
