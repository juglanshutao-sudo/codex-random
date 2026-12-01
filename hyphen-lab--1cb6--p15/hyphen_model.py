"""Hyphen Lab. Pure-Python supervised boundary classification for US English."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import math
import os
import random
import re
import tempfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "ushyphex.tex"
DEFAULT_MODEL = ROOT / "data" / "model.json"
SEED = 15061
EPOCHS = 9
FORMAT = "hyphen-lab-perceptron-1"
VOWELS = "aeiouy"


def normalized(word):
    if not re.fullmatch(r"[A-Za-z]{1,128}", word):
        raise ValueError("请输入 1 至 128 个 ASCII 英文字母组成的单词")
    return word.lower()


def decode(marked):
    if not isinstance(marked, str) or not re.fullmatch("[A-Za-z]+(?:-[A-Za-z]+)*", marked):
        raise ValueError("标注须为单词，各段之间用一个连字符分隔")
    parts = marked.lower().split("-")
    word = normalized("".join(parts))
    positions = set()
    offset = 0
    for part in parts[:-1]:
        offset += len(part)
        positions.add(offset)
    return word, positions


def marked_word(word, positions, marker="-"):
    return "".join((marker if i in positions else "") + char for i, char in enumerate(word))


def corpus():
    raw = DATA.read_text(encoding="ascii")
    body = re.search(r"\\hyphenation\{([^}]*)\}", re.sub(r"%[^\n]*", "", raw))
    words = {}
    for token in body.group(1).split():
        word, positions = decode(token)
        if word in words and positions != words[word]:
            raise ValueError(f"词表出现冲突标注 {word}")
        words[word] = positions
    return words


def fold(word):
    # Keep many inflected neighbours on the same side without a stemmer.
    bucket = int(sha256(("p15/group/" + word[:5]).encode()).hexdigest()[:8], 16) % 10
    return "test" if bucket < 2 else ("dev" if bucket == 2 else "train")


def features(word, i):
    left, right = ("^^^" + word[:i]), (word[i:] + "$$$")
    out = ["bias", f"edge:{min(i,4)}/{min(len(word)-i,4)}"]
    for size in (1, 2, 3, 4):
        out.append("L:" + left[-size:])
        out.append("R:" + right[:size])
    for a, b in ((1,1),(2,1),(1,2),(2,2),(3,1),(1,3),(3,2),(2,3)):
        out.append("X:" + left[-a:] + "|" + right[:b])
    def shape(text):
        return "".join("V" if c in VOWELS else "C" if c.isalpha() else c for c in text)
    out.append("shape:" + shape(left[-2:]) + "|" + shape(right[:2]))
    return out


def fit(words, epochs=EPOCHS):
    weights, totals, touched = defaultdict(int), defaultdict(int), defaultdict(int)
    # Cache examples only during training. The distributed model stores coefficients.
    data = [(features(w, i), 1 if i in positions else -1)
            for w, positions in sorted(words.items()) for i in range(1, len(w))]
    rng = random.Random(SEED)
    step = 0
    for _ in range(epochs):
        rng.shuffle(data)
        for active, label in data:
            step += 1
            positive = sum(weights.get(f, 0) for f in active) > 0
            if positive != (label == 1):
                for f in active:
                    totals[f] += weights[f] * (step - touched[f])
                    touched[f] = step
                    weights[f] += label
    # Average the post-update state at every training event, including the last.
    averaged = {f: round((totals[f] + (step + 1 - touched[f]) * v) / step, 6)
                for f, v in weights.items()}
    return {f: v for f, v in averaged.items() if v != 0}


def trained(corrections=None):
    words = {w: p for w, p in corpus().items() if fold(w) == "train"}
    corrections = dict(corrections or {})
    for word, label in corrections.items():
        key, pos = decode(label)
        if key != word:
            raise ValueError("勘误单词与标注不一致")
        words[key] = pos
    return {"format": FORMAT, "data_sha256": sha256(DATA.read_bytes()).hexdigest(),
            "seed": SEED, "epochs": EPOCHS, "training_words": len(words),
            "corrections": corrections, "weights": fit(words)}


def persist(path, model):
    # Atomic publication protects an existing model when interrupted.
    path = Path(path)
    fp = tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent,
                                     prefix=".hyphen-", delete=False)
    try:
        with fp:
            json.dump(model, fp, sort_keys=True, separators=(",", ":"), allow_nan=False)
            fp.write("\n")
        os.replace(fp.name, path)
    finally:
        Path(fp.name).unlink(missing_ok=True)


def restore(path):
    m = json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(m, dict) or m.get("format") != FORMAT:
        raise ValueError("模型格式或版本不受支持")
    if m.get("data_sha256") != sha256(DATA.read_bytes()).hexdigest():
        raise ValueError("模型对应的源词表与本地版本不同")
    if not isinstance(m.get("weights"), dict) or not m["weights"] or not all(
            type(v) in (int, float) and abs(v) <= 1e100 and math.isfinite(v) for v in m["weights"].values()):
        raise ValueError("模型权重无效")
    if not isinstance(m.get("corrections"), dict):
        raise ValueError("模型缺少勘误表")
    for key, label in m["corrections"].items():
        if decode(label)[0] != key:
            raise ValueError("勘误表不匹配")
    return m


def scores(model, word):
    return [sum(model["weights"].get(f, 0.) for f in features(word, i))
            for i in range(1, len(word))]


def guess(model, word, threshold=0.0):
    key = normalized(word)
    if key in model["corrections"]:
        return decode(model["corrections"][key])[1]
    return {i for i, s in enumerate(scores(model, key), 1) if s > threshold}


def adjacent_baseline(words):
    counts = defaultdict(lambda: [0, 0])
    for w, p in words.items():
        for i in range(1, len(w)):
            pair = counts[w[i-1:i+1]]
            pair[0] += i in p
            pair[1] += 1
    return {k for k, (pos, total) in counts.items() if pos*2 > total}


def measure(words, predict):
    tp = fp = fn = exact = total = 0
    errors = []
    for word, gold in sorted(words.items()):
        pred = predict(word)
        tp += len(gold & pred)
        fp += len(pred - gold)
        fn += len(gold - pred)
        exact += pred == gold
        total += len(word) - 1
        if pred != gold:
            errors.append({"word": word, "source": marked_word(word, gold),
                           "prediction": marked_word(word, pred),
                           "extra": sorted(pred - gold), "missing": sorted(gold - pred)})
    def ratio(a, b):
        return round(a/b, 5) if b else 0.
    return {"words": len(words), "boundaries": total, "tp": tp, "fp": fp, "fn": fn,
            "precision": ratio(tp, tp+fp), "recall": ratio(tp, tp+fn),
            "f1": ratio(2*tp, 2*tp+fp+fn), "exact_words": exact,
            "exact_rate": ratio(exact, len(words)), "errors": errors}


def evaluate(model):
    all_words = corpus()
    test = {w: p for w, p in all_words.items() if fold(w) == "test"}
    training = {w: p for w, p in all_words.items() if fold(w) == "train"}
    blocked = {w[:5] for w in test} & {w[:5] for w in model["corrections"]}
    if blocked:
        raise ValueError("此模型的人工勘误已覆盖测试组。请用原始发布模型运行独立评估")
    for w, label in model["corrections"].items():
        training[w] = decode(label)[1]
    from tex_patterns import PlainPatterns
    reference = PlainPatterns()
    pairs = adjacent_baseline(training)
    return {"protocol": "SHA256 of lower-case first five characters; buckets 0,1 held out",
            "counts": {f: sum(fold(w) == f for w in all_words) for f in ("train","dev","test")},
            "model": measure(test, lambda w: guess(model, w)),
            "plain_tex": measure(test, reference.positions),
            "agreement": measure(test, lambda w: guess(model, w) & reference.positions(w)),
            "adjacent_majority": measure(test, lambda w: {i for i in range(1,len(w)) if w[i-1:i+1] in pairs})}
