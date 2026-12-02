"""Offline document routing. Only body text enters the feature vector."""
from collections import Counter
import hashlib
import json
import math
import re
import unicodedata

VERSION = "nb-binary-counts-v1"
STOP = set("""a an the of in it to for on or and by with be as if at is are was were must shall can may should that this these those their its when which any all from into each other has have records record agencies agency nara""".split())
CJK = r"[\u3400-\u4dbf\u4e00-\u9fff]+"
WORDS = re.compile(CJK + r"|[^\W\d_]+", re.UNICODE)
DEFAULTS = {"min_known": 2, "min_coverage": 0.35, "min_margin": 1.0}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def normal(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def features(text):
    terms = set()
    for word in WORDS.findall(normal(text)):
        if re.fullmatch(CJK, word):
            terms.update(word[i:i + 2] for i in range(max(1, len(word) - 1)))
        elif len(word) > 1 and word not in STOP:
            terms.add(word)
    return terms


class Router:
    """Smoothed multinomial NB using a binary document vector and uniform prior."""
    def __init__(self, rows):
        bins = {}
        self.vocab = set()
        self.audit_only_ids = []
        self.learned_by_label = Counter()
        for row in rows:
            terms = features(row["text"])
            if not terms:
                self.audit_only_ids.append(row["id"])
                continue
            self.learned_by_label[row["label"]] += 1
            bins.setdefault(row["label"], Counter()).update(terms)
            self.vocab.update(terms)
        self.labels = sorted(bins)
        if len(bins) < 2:
            raise ValueError("training requires usable terms for at least two labels")
        missing = {row["label"] for row in rows} - set(bins)
        if missing:
            raise ValueError("labels without learnable examples: " + ", ".join(sorted(missing)))
        self.counts = bins
        self.log_den = {label: math.log(sum(count.values()) + len(self.vocab))
                        for label, count in bins.items()}

    def weight(self, term, label):
        return math.log1p(self.counts[label][term]) - self.log_den[label]

    def predict(self, text, policy=DEFAULTS):
        terms = features(text)
        known = sorted(terms & self.vocab)
        scores = {label: math.fsum(self.weight(t, label) for t in known) for label in self.labels}
        best, rival = sorted(scores, key=lambda label: (-scores[label], label))[:2]
        margin = scores[best] - scores[rival]
        coverage = len(known) / len(terms) if terms else 0
        reasons = []
        if len(known) < policy["min_known"]:
            reasons.append("too_few_known_terms")
        if coverage < policy["min_coverage"]:
            reasons.append("low_vocabulary_coverage")
        if margin < policy["min_margin"] or margin == 0:
            reasons.append("ambiguous_labels")
        effects = [(t, self.weight(t, best) - self.weight(t, rival)) for t in known]
        effects.sort(key=lambda item: (-abs(item[1]), item[0]))
        return {"proposal": None if reasons else best, "candidate": best, "runner_up": rival,
                "margin": round(margin, 6), "coverage": round(coverage, 6), "known": len(known),
                "terms": len(terms), "unknown": sorted(terms - self.vocab), "reasons": reasons,
                "evidence": [{"term": t, "log_ratio": round(value, 6)} for t, value in effects[:8]]}
