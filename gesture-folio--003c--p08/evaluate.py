"""Reproduce the preregistered UW XML writer-group and open-set evaluation."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree
import zipfile

from folio import load_model, save_model
from recognizer import distance, normalize, recognize, train

SHA256 = "c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6"
KNOWN = {"arrow","caret","check","circle","rectangle","triangle","v","x"}
METRICS = ("known_correct","known_wrong","known_review","unknown_accept","unknown_review")


def dataset(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA256:
        raise ValueError(f"expected original archive SHA256 {SHA256}, got {digest}")
    training, testing = [],[]
    with zipfile.ZipFile(path) as archive:
        for entry in sorted(archive.namelist()):
            hit = re.fullmatch(r"xml_logs/s(\d{2})/(fast|medium|slow)/([a-z_]+)(\d{2})\.xml",entry)
            if not hit:
                continue
            writer,speed,label,trial = hit.groups()
            fit = 2 <= int(writer) <= 7 and label in KNOWN and trial=="01"
            if not fit and not 8<=int(writer)<=11:
                continue
            root = ElementTree.fromstring(archive.read(entry))
            if int(root.get("Subject")) != int(writer) or root.get("Speed") != speed or int(root.get("Number")) != int(trial):
                raise ValueError(f"file/metadata mismatch: {entry}")
            points = [[int(p.get("X")),int(p.get("Y"))] for p in root.findall("Point")]
            row = {"id":entry,"writer":writer,"label":label,"points":points}
            (training if fit else testing).append(row)
    if (len(training),len(testing)) != (144,1920):
        raise ValueError("unexpected split sizes")
    return training,testing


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
    p.add_argument("archive",type=Path,help="original, locally downloaded XML ZIP")
    args = p.parse_args()
    print(json.dumps(evaluate(args.archive),indent=2,ensure_ascii=False))
