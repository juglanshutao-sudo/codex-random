"""Fit, inspect and reopen an editorial topic index on English prose."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import warnings
import zlib

import numpy as np
from scipy.optimize import nnls
from sklearn.decomposition import NMF
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from threadpoolctl import threadpool_limits

TOKEN = r"(?u)\b[a-z]{3,}\b"
FORMAT = "topic-lantern/1"


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                    encoding="utf-8")


def records(path, training):
    rows = []
    ids, groups, passages = set(), {}, {}
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"{path.name}:{i}: invalid JSON") from exc
        required = ["id", "text"] + (["group", "split"] if training else [])
        if not isinstance(rec, dict) or any(
                not isinstance(rec.get(k), str) or not rec[k].strip() for k in required):
            raise ValueError(f"{path.name}:{i}: expected nonempty strings for {required}")
        if rec["id"] in ids:
            raise ValueError(f"duplicate id: {rec['id']}")
        ids.add(rec["id"])
        if training:
            split = rec["split"]
            if split not in {"train", "holdout"}:
                raise ValueError(f"{rec['id']}: split must be train or holdout")
            if groups.setdefault(rec["group"], split) != split:
                raise ValueError(f"group crosses splits: {rec['group']}")
            key = " ".join(rec["text"].casefold().split())
            if passages.setdefault(key, split) != split:
                raise ValueError(f"duplicate text crosses splits: {rec['id']}")
        rows.append(rec)
    if not rows:
        raise ValueError(f"{path.name} is empty")
    if training and set(groups.values()) != {"train", "holdout"}:
        raise ValueError("both train and holdout groups are required")
    return rows


def fit_basis(matrix, k, seed):
    nmf = NMF(n_components=k, init="random", solver="cd", random_state=seed,
              tol=0.0002, max_iter=700)
    with warnings.catch_warnings(record=True) as notices:
        warnings.simplefilter("always", ConvergenceWarning)
        nmf.fit(matrix)
    basis = nmf.components_
    norms = np.linalg.norm(basis, axis=1)
    if np.any(norms == 0):
        raise ValueError("empty learned factor; reduce --topics")
    return basis / norms[:, None], {
        "iterations": int(nmf.n_iter_),
        "converged": not any(issubclass(w.category, ConvergenceWarning) for w in notices),
    }


def model_id(payload):
    return hashlib.sha256(encode(payload)).hexdigest()


class Model:
    def __init__(self, payload):
        if not isinstance(payload, dict) or payload.get("format") != FORMAT:
            raise ValueError("unsupported model format")
        self.payload = payload
        self.words = payload["words"]
        self.stop = frozenset(payload["stop_words"])
        self.idf = np.asarray(payload["idf"], dtype=float)
        self.h = np.asarray(payload["basis"], dtype=float)
        self.index = {word: i for i, word in enumerate(self.words)}
        if (not isinstance(self.words, list) or not self.words
                or not all(isinstance(w, str) for w in self.words)
                or len(self.index) != len(self.words)
                or self.idf.shape != (len(self.words),) or self.h.ndim != 2
                or self.h.shape[0] < 1 or self.h.shape[1] != len(self.words)
                or not np.isfinite(self.idf).all() or np.any(self.idf < 1)
                or not np.isfinite(self.h).all() or np.any(self.h < 0)
                or not np.allclose(np.linalg.norm(self.h, axis=1), 1)):
            raise ValueError("invalid vocabulary, IDF or normalized topic matrix")
        self.key = model_id(payload)

    def save(self, path):
        path.write_bytes(gzip.compress(encode({"sha256": self.key, "model": self.payload}),
                                       mtime=0))

    @classmethod
    def load(cls, path):
        raw = path.read_bytes()
        try:
            data = json.loads(gzip.decompress(raw))
        except (gzip.BadGzipFile, EOFError, zlib.error, ValueError) as exc:
            raise ValueError(f"{path.name}: invalid or damaged compressed JSON model") from exc
        if not isinstance(data, dict) or "model" not in data or data.get("sha256") != model_id(data["model"]):
            raise ValueError("model integrity check failed")
        return cls(data["model"])

    def vector(self, text):
        tokens = [w for w in re.findall(TOKEN, text.lower()) if w not in self.stop]
        known = Counter(self.index[w] for w in tokens if w in self.index)
        x = np.zeros(len(self.words))
        for i, n in known.items():
            x[i] = (1 + math.log(n)) * self.idf[i]
        norm = np.linalg.norm(x)
        if norm:
            x /= norm
        return x, len(tokens), sum(known.values())

    def project(self, rec):
        x, total, known = self.vector(rec["text"])
        result = {"id": rec["id"], "tokens": total, "known": known,
                  "coverage": known / total if total else 0.0}
        if "group" in rec:
            result["group"] = rec["group"]
        if known:
            weights, residual = nnls(self.h.T, x)
        else:
            weights, residual = np.zeros(len(self.h)), None
        shares = weights / weights.sum() if weights.sum() else weights
        order = np.argsort(-shares, kind="stable")
        winner = int(order[0])
        active = bool(weights.sum())
        evidence = x * self.h[winner]
        top_words = [self.words[i] for i in np.argsort(-evidence, kind="stable")[:5]
                     if active and evidence[i] > 0]
        result.update(topic=winner + 1 if active else None, shares=shares.tolist(),
                      coefficients=weights.tolist(), residual=residual, evidence_words=top_words,
                      status=("assigned" if active else "no_factor" if known else "no_vocabulary"))
        return result


def card_set(model, training, projections):
    cards = []
    for j, row in enumerate(model.h):
        candidates = sorted(zip(training, projections),
                            key=lambda pair: -pair[1]["coefficients"][j])
        representatives, used_groups = [], set()
        for rec, prediction in candidates:
            strength = prediction["coefficients"][j]
            if strength <= 0 or len(representatives) == 3:
                break
            if rec["group"] in used_groups:
                continue
            used_groups.add(rec["group"])
            representatives.append({"id": rec["id"], "group": rec["group"],
                                    "line": rec.get("line"), "text": rec["text"],
                                    "coefficient": strength, "share": prediction["shares"][j]})
        cards.append({"topic": j+1,
                      "terms": [{"word": model.words[i], "weight": float(row[i])}
                                for i in np.argsort(-row, kind="stable")[:10] if row[i] > 0],
                      "representatives": representatives})
    return {"model_sha256": model.key, "topics": cards}


def render(cards, labels):
    if not isinstance(labels, dict):
        raise ValueError("labels file must contain a JSON object")
    if labels.get("model_sha256") != cards["model_sha256"]:
        raise ValueError("labels belong to another model")
    names = labels.get("labels")
    valid = {str(c["topic"]) for c in cards["topics"]}
    if not isinstance(names, dict) or not set(names) <= valid or any(
            not isinstance(v, str) or "\n" in v or "\r" in v for v in names.values()):
        raise ValueError("expected topic numbers mapped to single-line labels")
    lines = ["# 文集主题索引", "", "词权重为单位长度主题向量的坐标。选段按投影系数排序，每篇至多入选一次。",
             "", f"模型指纹 `{cards['model_sha256']}`", ""]
    for card in cards["topics"]:
        k = card["topic"]
        terms = card["terms"]
        name = names.get(str(k)) or " · ".join(t["word"] for t in terms[:3])
        lines.extend([f"## {k}. {name}", "", "　".join(
            f"{t['word']} ({t['weight']:.3f})" for t in terms), ""])
        for p in card["representatives"]:
            loc = f"，原文件第 {p['line']} 行" if p["line"] else ""
            lines.extend([f"**{p['id']}**（{p['group']}{loc}），系数 {p['coefficient']:.3f}，"
                          f"本段归一化份额 {p['share']:.1%}。", "", "> "+p["text"].replace("\n","\n> "), ""])
    return "\n".join(lines)


def evaluate(six, one, groups):
    valid = [(a,b,g) for a,b,g in zip(six, one, groups) if a["known"]]
    if not valid:
        return {"status": "no_covered_holdout", "covered_paragraphs": 0, "paragraphs": len(six),
                "relative_error": None, "baseline_relative_error": None, "by_group": {}}

    def summarize(triples):
        # Each covered TF-IDF row has unit L2 norm.
        return {"paragraphs": len(triples),
                "relative_error": math.sqrt(sum(a["residual"]**2 for a,_,_ in triples) / len(triples)),
                "baseline_relative_error": math.sqrt(sum(b["residual"]**2 for _,b,_ in triples) / len(triples))}

    result = summarize(valid)
    result.update(status="ok", covered_paragraphs=len(valid), paragraphs=len(six),
                  error_reduction=1-result["relative_error"]/result["baseline_relative_error"]
                  if result["baseline_relative_error"] > 0 else None,
                  by_group={g: summarize([t for t in valid if t[2]==g])
                            for g in sorted({g for _,_,g in valid})})
    return result


def train(path, destination, k, seed):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    data = records(path, True)
    training = [r for r in data if r["split"]=="train"]
    held = [r for r in data if r["split"]=="holdout"]
    vec = TfidfVectorizer(token_pattern=TOKEN, stop_words="english", min_df=2,
                          max_features=1600, sublinear_tf=True)
    x = vec.fit_transform([r["text"] for r in training])
    if not 2 <= k <= min(x.shape):
        raise ValueError(f"--topics must be between 2 and {min(x.shape)}")
    payload = {"format": FORMAT, "words": vec.get_feature_names_out().tolist(),
               "idf": vec.idf_.tolist(), "stop_words": sorted(ENGLISH_STOP_WORDS)}
    h, details = fit_basis(x, k, seed)
    h1, baseline_details = fit_basis(x, 1, seed)
    model, baseline = (Model({**payload, "basis": b.tolist()}) for b in (h,h1))
    fitted = [model.project(r) for r in training]
    unseen = [model.project(r) for r in held]
    baseline_unseen = [baseline.project(r) for r in held]
    metrics = evaluate(unseen, baseline_unseen, [r["group"] for r in held])
    metrics.update(model_sha256=model.key, corpus_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   seed=seed, topics=k, train_paragraphs=len(training), train_groups=len({r["group"] for r in training}),
                   holdout_groups=len({r["group"] for r in held}), vocabulary=len(model.words),
                   fit=details, baseline_fit=baseline_details)
    cards = card_set(model, training, fitted)
    labels = {"model_sha256": model.key, "labels": {str(i+1): "" for i in range(k)}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".lantern-", dir=destination.parent))
    try:
        model.save(staging / "model.json.gz")
        write_json(staging / "metrics.json", metrics)
        write_json(staging / "cards.json", cards)
        write_json(staging / "labels.json", labels)
        (staging / "index.md").write_text(render(cards, labels), encoding="utf-8")
        with (staging / "paragraphs.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(["id","group","split","topic","status","coverage","residual","baseline_residual"]
                            + [f"topic_{i+1}_share" for i in range(k)])
            for rec,p,b in zip(training+held, fitted+unseen, [None]*len(training)+baseline_unseen):
                writer.writerow([rec["id"],rec["group"],rec["split"],p["topic"],p["status"],p["coverage"],
                                 p["residual"],b["residual"] if b else None,*p["shares"]])
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    f = commands.add_parser("fit", help="learn from train groups and evaluate held-out groups")
    f.add_argument("corpus", type=Path)
    f.add_argument("destination", type=Path)
    f.add_argument("--topics", type=int, default=6)
    f.add_argument("--seed", type=int, default=1301)
    p = commands.add_parser("predict", help="open a saved model and project new paragraphs")
    p.add_argument("model", type=Path)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--input", type=Path)
    r = commands.add_parser("render", help="render a named editorial index to stdout")
    r.add_argument("run", type=Path)
    r.add_argument("--labels", type=Path)
    args = parser.parse_args()
    if args.command == "fit":
        metrics = train(args.corpus, args.destination, args.topics, args.seed)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
    elif args.command == "predict":
        model = Model.load(args.model)
        data = records(args.input, False) if args.input else [{"id":"query","text":args.text}]
        for rec in data:
            print(json.dumps(model.project(rec), ensure_ascii=False, allow_nan=False))
    else:
        labels = args.labels or args.run / "labels.json"
        sys.stdout.write(render(json.loads((args.run/"cards.json").read_text(encoding="utf-8")),
                     json.loads(labels.read_text(encoding="utf-8"))))


if __name__ == "__main__":
    try:
        with threadpool_limits(limits=1):
            main()
    except (OSError, ValueError, TypeError, KeyError, EOFError, RuntimeError) as exc:
        sys.exit(f"lantern: {exc}")
