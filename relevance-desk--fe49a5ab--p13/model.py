"""Sparse lexical retrieval and explicit per-query relevance feedback."""
from collections import Counter
from hashlib import sha256
from math import fsum, log, sqrt
import re
import unicodedata


def terms(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def title_key(title):
    return " ".join(terms(title))


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


def normalize(weights):
    norm = sqrt(fsum(value * value for value in weights.values()))
    return {token: value / norm for token, value in weights.items() if value} if norm else {}


def fit(texts):
    frequencies = Counter()
    size = 0
    for text in texts:
        size += 1
        frequencies.update(set(terms(text)))
    if not frequencies:
        raise ValueError("corpus has no searchable terms")
    return {token: 1 + log((1 + size) / (1 + count)) for token, count in frequencies.items()}


def vector(text, idf):
    counts = Counter(terms(text))
    return normalize({token: (1 + log(count)) * idf[token]
                      for token, count in counts.items() if token in idf})


def feedback(query, vectors, judgments):
    weights = Counter(query)
    for label, weight in (("relevant", 0.75), ("nonrelevant", -0.15)):
        selected = sorted(doc for doc, value in judgments.items() if value == label)
        for doc in selected:
            for token, value in vectors[doc].items():
                weights[token] += weight * value / len(selected)
    return normalize({token: value for token, value in weights.items() if value > 0})


def contributions(doc, query):
    return {term: weight * query[term] for term, weight in doc.items() if term in query}


def rank(vectors, query, tie_keys):
    scored = [(doc, fsum(contributions(vec, query).values())) for doc, vec in vectors.items()]
    return sorted(scored, key=lambda pair: (-pair[1], tie_keys[pair[0]], pair[0]))
