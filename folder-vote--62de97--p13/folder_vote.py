"""Rank archive categories from labelled relative paths without reading those files."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False,
                                     encoding="utf-8") as f:
        name = f.name
        try:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def relative(s):
    if not isinstance(s, str) or not s or "\\" in s or any(ord(c) < 32 for c in s):
        raise ValueError("expected a nonempty relative slash-separated path")
    if re.match(r"[A-Za-z]:", s) or any(p in ("", ".", "..") for p in s.split("/")):
        raise ValueError("absolute paths and empty, dot or parent components are unsupported")
    return s


def words(value):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", value)
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", text).casefold())


def rows(value):
    if not isinstance(value, list) or not value:
        raise ValueError("expected nonempty labelled JSON array")
    seen = set()
    for row in value:
        if not isinstance(row, dict) or set(row) != {"path", "group", "label"}:
            raise ValueError("labelled entries require path, group, label")
        path = relative(row["path"])
        if path in seen or not all(isinstance(row[k], str) and row[k].strip() for k in ("label","group")):
            raise ValueError("duplicate path or missing group/label")
        seen.add(path)
    return value


def features(path, masked):
    parts = path.split("/")
    stem, ext = os.path.splitext(parts[-1])
    fields = [("dir", p, 0.55) for p in parts[:-1]] + [("stem", stem, 1.0), ("ext", ext, 0.35)]
    out = {}
    for prefix, component, weight in fields:
        for token in words(component):
            if token not in masked:
                out[prefix + "=" + token] = weight
    return out


def normal(v):
    scale = math.sqrt(sum(w*w for w in v.values()))
    return {k:w/scale for k,w in v.items()} if scale else {}


class Model:
    def __init__(self, data):
        self.labels = sorted({r["label"] for r in data})
        if len(self.labels) < 2:
            raise ValueError("training requires at least two categories")
        self.masked = {w for label in self.labels for w in words(label)}
        docs = [features(r["path"], self.masked) for r in data]
        df = Counter(k for doc in docs for k in doc)
        self.idf = {k: 1 + math.log((1 + len(docs))/(1 + n)) for k,n in df.items()}
        centers = {label:Counter() for label in self.labels}
        for doc,row in zip(docs,data):
            centers[row["label"]].update(self.vector(doc))
        self.centers = {label:normal(c) for label,c in centers.items()}

    def vector(self, doc):
        return normal({k:w*self.idf[k] for k,w in doc.items() if k in self.idf})

    def predict(self, path, similarity_floor=0.30, margin_floor=0.12):
        doc = features(path, self.masked)
        v = self.vector(doc)
        scores = sorted(((sum(w*c.get(k,0) for k,w in v.items()), label)
                         for label,c in self.centers.items()),key=lambda x:(-x[0],x[1]))
        (score,winner),(second,rival) = scores[:2]
        evidence = sorted(((w*(self.centers[winner].get(k,0)-self.centers[rival].get(k,0)), k)
                           for k,w in v.items()),key=lambda x:(-abs(x[0]),x[1]))
        reason = "accepted"
        if not any(k.startswith("stem=") for k in v):
            reason = "no known filename word"
        elif score < similarity_floor:
            reason = "low similarity"
        elif score-second < margin_floor:
            reason = "close competing categories"
        return {"suggestion":winner if reason=="accepted" else None,"reason":reason,
                "top":winner,"runner_up":rival,"similarity":round(score,6),
                "margin":round(score-second,6),"unknown":sorted(doc.keys()-v.keys()),
                "evidence":[[k,round(w,6)] for w,k in evidence if w]}


def make_plan(data, paths):
    model = Model(data)
    if not isinstance(paths,list) or not paths:
        raise ValueError("paths must be a nonempty JSON list")
    paths = [relative(p) for p in paths]
    if len(set(paths)) != len(paths):
        raise ValueError("duplicate candidate path")
    return {"format":1,"training_sha256":digest(data),"labels":model.labels,"items":[
        {"path":p,**model.predict(p),"decision":None} for p in paths]}


def approved(data, plan):
    if not isinstance(plan,dict) or plan.get("format")!=1 or plan.get("training_sha256")!=digest(data):
        raise ValueError("plan does not match this training set and version")
    if not isinstance(plan.get("items"),list) or not all(isinstance(i,dict) and "path" in i for i in plan["items"]):
        raise ValueError("invalid plan items")
    expected=make_plan(data,[i["path"] for i in plan["items"]])
    updates=[]
    for item,source in zip(plan["items"],expected["items"]):
        if {**item, "decision":None} != source:
            raise ValueError("prediction evidence was edited; change decision only")
        choice=item.get("decision")
        if not isinstance(choice,dict):
            raise ValueError("every row requires an explicit decision")
        if choice=={"skip":True}:continue
        if set(choice)!={"label","group"} or choice["label"] not in expected["labels"]:
            raise ValueError("decision requires a known label and source group")
        updates.append({"path":item["path"],**choice})
    return rows(updates) if updates else []


def held_out_groups(data):
    for group in sorted({r["group"] for r in data}):
        train = [r for r in data if r["group"] != group]
        test = [r for r in data if r["group"] == group]
        counts = Counter(r["label"] for r in train)
        majority = min(counts, key=lambda k: (-counts[k], k)) if counts else None
        model = Model(train) if len(counts) >= 2 else None
        fold = {"group": group, "train_rows": len(train), "test_rows": len(test),
                "train_labels": sorted(counts), "trainable": model is not None,
                "unseen_labels": sorted({r["label"] for r in test} - counts.keys())}
        yield fold, test, model, majority


def evaluate(data, scenario="original", similarity_floor=0.30, margin_floor=0.12):
    reports, folds = [], []
    for fold, test, model, majority in held_out_groups(data):
        folds.append(fold)
        for i, row in enumerate(test):
            path = row["path"]
            stem, ext = os.path.splitext(path.rsplit("/", 1)[-1])
            if scenario == "numbered scan":
                path = f"scanner/{i:04d}{ext}"
            elif scenario == "invoice prefix":
                path = f"forwarded/invoice-{stem}{ext}"
            if model is None:
                pred = {"suggestion": None, "reason": "untrainable fold"}
            else:
                pred = model.predict(path, similarity_floor, margin_floor)
            reports.append({**row, "evaluated_path": path, "majority": majority, **pred})
    accepted = [r for r in reports if r["suggestion"] is not None]
    return {"method": "leave-one-group-out", "n": len(data), "accepted": len(accepted),
            "correct_accepted": sum(r["suggestion"] == r["label"] for r in accepted),
            "majority_correct_on_accepted": sum(r["majority"] == r["label"] for r in accepted),
            "majority_correct": sum(r["majority"] == r["label"] for r in reports),
            "untrainable_rows": sum(f["test_rows"] for f in folds if not f["trainable"]),
            "folds": folds, "rows": reports}


def stress(data):
    settings = [(0.15, 0.05), (0.30, 0.12), (0.50, 0.25)]
    result = []
    for scenario in ["original", "numbered scan", "invoice prefix"]:
        for similarity, margin in settings:
            report = evaluate(data, scenario, similarity, margin)
            failures = [r for r in report["rows"] if r["label"] != r["suggestion"]]
            wrong = sorted(failures, key=lambda r: r["suggestion"] is None)
            result.append({"scenario": scenario, "similarity_floor": similarity,
                           "margin_floor": margin,
                           **{k: report[k] for k in ("n", "untrainable_rows", "accepted",
                              "correct_accepted", "majority_correct_on_accepted")},
                           "first_failure": wrong[0] if wrong else None})
    return {"method": "held-out path transforms with unchanged training paths",
            "default_thresholds": [0.30, 0.12], "cells": result}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    for name in ("plan","evaluate","stress","feedback","export"):
        cmd=modes.add_parser(name)
        cmd.add_argument("training",type=Path)
        if name not in ("evaluate","stress"):cmd.add_argument("input",type=Path)
        cmd.add_argument("output",type=Path)
    args=parser.parse_args()
    sources=[args.training]+([args.input] if hasattr(args,"input") else [])
    try:
        if any(args.output.resolve()==p.resolve() or (args.output.exists() and args.output.samefile(p)) for p in sources):
            raise ValueError("output must differ from inputs")
        data=rows(read(args.training))
        if args.mode=="evaluate": result=evaluate(data)
        elif args.mode=="stress": result=stress(data)
        elif args.mode=="plan": result=make_plan(data,read(args.input))
        else:
            updates=approved(data,read(args.input))
            if args.mode=="feedback":
                replacements={r["path"]:r for r in updates}
                result=[r for r in data if r["path"] not in replacements]+updates
            else:result=updates
        write(args.output,result)
    except (OSError,ValueError,TypeError) as exc:
        parser.exit(2,f"folder-vote: {exc}\n")


if __name__=="__main__":
    main()
