"""Sparse, greedily decoded averaged perceptron and paired holdout scoring."""
import gzip
import hashlib
import heapq
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

UPOS = set("ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X".split())


def normalize(word):
    return unicodedata.normalize("NFC", word.casefold())


def digest(value):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


def fingerprint(words):
    return digest([normalize(w) for w in words])


def read_corpus(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    result, words, tags = [], [], []
    with opener(path, "rt", encoding="utf8") as source:
        for line_no, line in enumerate(source, 1):
            line = line.rstrip("\r\n")
            if not line:
                if words:
                    result.append((words, tags))
                    words, tags = [], []
                continue
            if line.startswith("#"):
                continue
            fields = line.split("\t")
            if len(fields) != 10:
                raise ValueError(f"{path}:{line_no}: expected 10 CoNLL-U fields")
            index, word, _, tag = fields[:4]
            if re.fullmatch(r"[0-9]+(?:-|\.)[0-9]+", index):
                continue
            if index != str(len(words) + 1) or not word or tag not in UPOS:
                raise ValueError(f"{path}:{line_no}: invalid token ID, form or UPOS")
            words.append(word)
            tags.append(tag)
    if words:
        result.append((words, tags))
    if not result:
        raise ValueError(f"{path}: empty corpus")
    return result


def features(words, normalized, i, history):
    word = words[i]
    lower = normalized[i]
    left = normalized[i-1] if i else "<BOS>"
    right = normalized[i+1] if i+1 < len(words) else "<EOS>"
    shape = "".join("D" if c.isdigit() else "X" if c.isupper() else "x" if c.islower() else c for c in word)
    shape = re.sub(r"(.)\1+", r"\1", shape)
    prev, older = history[-1], history[-2]
    return ("bias", "word="+lower, "shape="+shape, "pre="+lower[:2],
            "suf1="+lower[-1:], "suf2="+lower[-2:], "suf3="+lower[-3:],
            "left="+left, "right="+right, "prev="+prev, "prev2="+older+"/"+prev,
            "prev+word="+prev+"/"+lower)


def scores(weights, labels, feats):
    values = dict.fromkeys(labels, 0.0)
    for feature in feats:
        for tag, weight in weights.get(feature, {}).items():
            values[tag] += weight
    return values


def majority(counts):
    return min(counts, key=lambda label: (-counts[label], label))


def train(samples, epochs=4, seed=17):
    if not samples or epochs < 1:
        raise ValueError("positive epoch count and training sentences required")
    counts, lex = Counter(), defaultdict(Counter)
    memo = []
    for words, tags in samples:
        norm = [normalize(w) for w in words]
        for word, tag in zip(norm, tags, strict=True):
            lex[word][tag] += 1
            counts[tag] += 1
        memo.append((words, norm, tags))
    labels = sorted(counts)
    weights = defaultdict(dict)
    totals, changed = defaultdict(float), defaultdict(int)
    order = list(range(len(samples)))
    rng = random.Random(seed)
    time, mistakes = 0, []
    for _ in range(epochs):
        rng.shuffle(order)
        errors = 0
        for n in order:
            words, norm, tags = memo[n]
            history = ["<S2>", "<S>"]
            for i, truth in enumerate(tags):
                feats = features(words, norm, i, history)
                values = scores(weights, labels, feats)
                guess = max(labels, key=values.get)
                history.append(guess)
                if guess != truth:
                    errors += 1
                    for feat in feats:
                        row = weights[feat]
                        for label, delta in ((truth, 1), (guess, -1)):
                            key = (feat, label)
                            old = row.get(label, 0)
                            totals[key] += (time - changed[key]) * old
                            changed[key] = time
                            row[label] = old + delta
                time += 1
        mistakes.append(errors)
    averaged = {}
    for feat, row in weights.items():
        out = {}
        for label, final in row.items():
            key = (feat, label)
            avg = (totals[key] + (time - changed[key]) * final) / time
            if avg:
                out[label] = avg
        if out:
            averaged[feat] = out
    return dict(format="margin-tagger-1", labels=labels, weights=averaged,
                lexicon=dict(lex), fallback=majority(counts),
                train_fingerprints=sorted({fingerprint(w) for w, _ in samples}),
                training=dict(sentences=len(samples), tokens=sum(counts.values()),
                              sequence_sha256=digest(samples), epochs=epochs, seed=seed,
                              mistakes=mistakes))


def predict(model, words, explain=False):
    norm = [normalize(w) for w in words]
    history = ["<S2>", "<S>"]
    for i in range(len(words)):
        feats = features(words, norm, i, history)
        sc = scores(model["weights"], model["labels"], feats)
        ranked = sorted(sc, key=lambda tag: (-sc[tag], tag))
        best = ranked[0]
        other = ranked[1] if len(ranked) > 1 else None
        history.append(best)
        margin = sc[best] - sc[other] if other else None
        row = dict(tag=best, runner=other, margin=margin, seen=norm[i] in model["lexicon"])
        if explain:
            contrasts = []
            for feat in feats:
                weights = model["weights"].get(feat, {})
                contrasts.append((feat, weights.get(best, 0) - weights.get(other, 0)))
            row["effects"] = sorted(contrasts, key=lambda item: -abs(item[1]))[:4] if other else []
        yield row


def margin_rank(gap):
    # Worksheet precision determines the ordering visible to annotators.
    return round(float(gap), 8) if gap is not None and gap != "" else float("inf")


def evaluate(model, samples, review_budget=None):
    if review_budget is not None and review_budget < 1:
        raise ValueError("review budget must be positive")
    review_candidates = []
    known = set(model["train_fingerprints"])
    visited = set()
    stats = {k: Counter(n=0, model_correct=0, baseline_correct=0) for k in ("overall", "known", "oov")}
    confusion = Counter()
    overlap = duplicate = 0
    for words, tags in samples:
        key = fingerprint(words)
        if key in known:
            overlap += 1
            continue
        if key in visited:
            duplicate += 1
            continue
        visited.add(key)
        for word, truth, row in zip(words, tags, predict(model, words), strict=True):
            votes = model["lexicon"].get(normalize(word))
            base = majority(votes) if votes else model["fallback"]
            for name in ("overall", "known" if votes else "oov"):
                stats[name]["n"] += 1
                stats[name]["model_correct"] += row["tag"] == truth
                stats[name]["baseline_correct"] += base == truth
            if review_budget is not None:
                review_candidates.append((margin_rank(row["margin"]), row["tag"] != truth))
            if row["tag"] != truth:
                confusion[(truth, row["tag"])] += 1
    if not visited:
        raise ValueError("no independent holdout sentences after overlap exclusion")
    for row in stats.values():
        for method in ("model", "baseline"):
            row[method+"_accuracy"] = row[method+"_correct"] / row["n"] if row["n"] else None
    result = dict(input_sentences=len(samples), evaluated_sentences=len(visited),
                excluded_training_overlap=overlap, excluded_holdout_duplicates=duplicate,
                **stats, top_errors=[dict(gold=a, predicted=b, count=n) for (a,b), n in confusion.most_common(12)])
    if review_budget is not None:
        # nsmallest is stable for equal keys. Only gaps participate in selection.
        selected = heapq.nsmallest(review_budget, review_candidates, key=lambda item: item[0])
        captured = sum(error for _, error in selected)
        total_errors = sum(confusion.values())
        result["review_budget"] = dict(
            requested_tokens=review_budget, eligible_tokens=len(review_candidates),
            selected_tokens=len(selected), total_errors=total_errors,
            errors_captured=captured, errors_missed=total_errors-captured,
            precision=captured/len(selected), error_recall=captured/total_errors if total_errors else None,
            uniform_sample_expected_captured=len(selected)*total_errors/len(review_candidates))
    return result
