"""Offline sentence boundary classifier. Offsets count Unicode code points."""
import hashlib
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

MARK = re.compile(r"""[.?!。！？…]+["'’”»）)\]}」』]*""")
MARKS = ".?!。！？…"
WORD_LEFT = re.compile(r"([\w]+(?:\.[\w]+)*)\Z")
WORD_RIGHT = re.compile(r"""\s*["'“‘«(\[「『]*([\w]+)""")
SCHEMA = "period-clerk.logistic.v1"


def source_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def identity(text):
    return source_hash(" ".join(text.split()))


def read_documents(path):
    docs = []
    ids, hashes = set(), set()
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError(f"line {number}: a nonempty document id is required")
        if not isinstance(row.get("text"), str) or not row["text"].strip():
            raise ValueError(f"line {number}: text is empty")
        ends = row.get("ends")
        if not isinstance(ends, list) or any(type(e) is not int or not 0 < e <= len(row["text"]) for e in ends):
            raise ValueError(f"line {number}: invalid ends")
        if ends != sorted(set(ends)):
            raise ValueError(f"line {number}: ends must be sorted and unique")
        h = identity(row["text"])
        if row["id"] in ids or h in hashes:
            raise ValueError(f"line {number}: duplicate document id or text")
        ids.add(row["id"])
        hashes.add(h)
        docs.append(row)
    if not docs:
        raise ValueError("empty dataset")
    return docs


def shape(token):
    if not token:
        return "none"
    if token[0].isdigit():
        return "digit"
    if token.isupper():
        return "upper"
    return "title" if token[0].isupper() else "other"


def candidates(text):
    last = len(text.rstrip())
    for match in MARK.finditer(text):
        start, end = match.span()
        if end >= last:
            continue
        mark = match.group().rstrip('"\'’”»）)]}」』')
        # Bounded windows keep work linear for long records.
        left = WORD_LEFT.search(text[max(0, start - 64):start])
        right = WORD_RIGHT.match(text, end)
        word = left[1] if left else ""
        after = right[1] if right else ""
        kind = shape(after)
        gap = "gap" if text[end:end + 1].isspace() else "adjacent"
        length = str(min(6, len(word)))
        features = (
            "bias", "p=" + mark[:4], "gap=" + gap, "l=" + word.lower()[-32:],
            "r=" + after.lower()[:32], "ls=" + shape(word), "rs=" + kind,
            "len=" + length, "length/right=" + length + "/" + kind,
            "closed=" + str(len(match.group()) != len(mark)),
            "innerdot=" + str("." in word), "gap/right=" + gap + "/" + kind,
        )
        yield {"mark_start": start, "mark_end": start + len(mark), "end": end, "features": features}


def probability(weights, features):
    total = sum(weights.get(key, 0) for key in features)
    return 1.0 / (1.0 + math.exp(-max(-40, min(40, total))))


def fit(docs, corrections=()):
    sources = {doc["id"]: doc["text"] for doc in docs}
    rows = {}
    for doc in docs:
        ends = set(doc["ends"])
        rows[doc["id"]] = {c["end"]: int(c["end"] in ends) for c in candidates(doc["text"])}
    hashes = {identity(text): id_ for id_, text in sources.items()}
    for edit in corrections:
        id_, text = edit["id"], edit["text"]
        if (id_ in sources and sources[id_] != text) or hashes.get(identity(text), id_) != id_:
            raise ValueError("conflicting training document identity")
        sources[id_] = text
        hashes[identity(text)] = id_
        rows.setdefault(id_, {}).update(edit["labels"])
    examples = [(c["features"], rows[id_][c["end"]])
                for id_, text in sources.items() for c in candidates(text) if c["end"] in rows[id_]]
    counts = Counter(label for _, label in examples)
    if not counts[0] or not counts[1]:
        raise ValueError("training needs positive and negative internal candidate labels")
    rng = random.Random(47)
    weights = {}
    for epoch in range(22):
        rng.shuffle(examples)
        step = 0.12 / math.sqrt(1 + epoch)
        for features, label in examples:
            gradient = label - probability(weights, features)
            for key in features:
                weights[key] = weights.get(key, 0) + step * gradient
    return {"schema": SCHEMA, "weights": weights, "training": [
        {"id": id_, "identity": identity(text), "sha256": source_hash(text)}
        for id_, text in sources.items()], "labels": {"positive": counts[1], "negative": counts[0]}}


def metrics(counts):
    tp, fp, fn = [counts[k] for k in ("tp", "fp", "fn")]
    return {**{k: counts[k] for k in ("tp", "fp", "tn", "fn")},
            "precision": tp / max(1, tp + fp), "recall": tp / max(1, tp + fn),
            "f1": 2 * tp / max(1, 2 * tp + fp + fn)}


def evaluate(model, docs):
    names = ("model", "split_all", "space_upper")
    total = {k: Counter() for k in names}
    per_doc, errors = [], []
    train_ids = {d["id"] for d in model["training"]}
    train_text = {d["identity"] for d in model["training"]}
    for doc in docs:
        text = doc["text"]
        if doc["id"] in train_ids or identity(text) in train_text:
            raise ValueError(f"held-out document was used in training: {doc['id']}")
        gold = {e for e in doc["ends"] if e < len(text.rstrip())}
        found = list(candidates(text))
        pool = {c["end"] for c in found}
        preds = {k: set() for k in names}
        for c in found:
            e = c["end"]
            preds["split_all"].add(e)
            if re.match(r"""\s+(?:[“"'‘]|[A-Z])""", text[e:e + 64]):
                preds["space_upper"].add(e)
            if probability(model["weights"], c["features"]) >= .5:
                preds["model"].add(e)
        record = {"id": doc["id"]}
        for name, chosen in preds.items():
            counts = Counter(tp=len(chosen & gold), fp=len(chosen - gold),
                             tn=len(pool - chosen - gold), fn=len(gold - chosen))
            record[name] = metrics(counts)
            total[name].update(counts)
        for e in sorted(gold ^ preds["model"]):
            errors.append({"id": doc["id"], "end": e, "gold": int(e in gold),
                           "candidate": e in pool, "left": text[max(0, e-35):e], "right": text[e:e+35]})
        per_doc.append(record)
    return {"overall": {k: metrics(v) for k, v in total.items()}, "documents": per_doc, "errors": errors}


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
