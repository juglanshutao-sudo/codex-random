"""Validation of the public format produced by engine.train."""
from collections import Counter
import re
import sys

from engine import UPOS, majority, normalize


def require(condition, field, expected):
    if not condition:
        raise ValueError(f"invalid model {field}: {expected}")


def occurrence_count(value):
    return type(value) is int and value > 0


def sha256(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def validate_model(model):
    require(isinstance(model, dict) and model.get("format") == "margin-tagger-1",
            "format", "expected margin-tagger-1")
    labels = model.get("labels")
    require(isinstance(labels, list) and labels and
            all(isinstance(tag, str) and tag in UPOS for tag in labels) and
            len(set(labels)) == len(labels), "labels", "expected a unique nonempty UPOS list")
    classes = set(labels)
    training = model.get("training")
    require(isinstance(training, dict), "training", "expected training metadata")
    for field in ("sentences", "tokens", "epochs"):
        require(occurrence_count(training.get(field)), "training."+field, "expected positive integer")
    tokens, sentences, epochs = (training[k] for k in ("tokens", "sentences", "epochs"))
    require(tokens >= sentences, "training.tokens", "fewer tokens than sentences")
    require(type(training.get("seed")) is int, "training.seed", "expected integer")
    require(sha256(training.get("sequence_sha256")), "training.sequence_sha256", "expected SHA-256")
    mistakes = training.get("mistakes")
    require(isinstance(mistakes, list) and len(mistakes) == epochs and
            all(type(n) is int and 0 <= n <= tokens for n in mistakes),
            "training.mistakes", "expected one valid error count per epoch")
    if "sources" in training:
        sources = training["sources"]
        require(isinstance(sources, list) and sources and all(isinstance(s, str) and s for s in sources),
                "training.sources", "expected nonempty source names")
    fingerprints = model.get("train_fingerprints")
    require(isinstance(fingerprints, list) and 0 < len(fingerprints) <= sentences and
            all(sha256(h) for h in fingerprints) and len(set(fingerprints)) == len(fingerprints),
            "train_fingerprints", "expected unique training sentence digests")

    lexicon = model.get("lexicon")
    require(isinstance(lexicon, dict) and lexicon, "lexicon", "expected word counts")
    counts = Counter()
    for word, votes in lexicon.items():
        require(word and normalize(word) == word, "lexicon", "expected normalized word")
        require(isinstance(votes, dict) and votes and votes.keys() <= classes and
                all(occurrence_count(n) for n in votes.values()), f"lexicon[{word!r}]",
                "expected positive counts for observed labels")
        counts.update(votes)
    require(counts.keys() == classes and counts.total() == tokens,
            "lexicon", "label inventory or token total disagrees with training metadata")
    require(model.get("fallback") == majority(counts), "fallback", "expected training majority label")

    weights = model.get("weights")
    require(isinstance(weights, dict), "weights", "expected feature weight map")
    # One update changes an individual parameter by at most one unit. Keep ample
    # headroom for the twelve-term score and the difference of two such scores.
    max_weight = min(tokens * epochs, sys.float_info.max / 64)
    for feature, row in weights.items():
        require(feature and isinstance(row, dict) and row and row.keys() <= classes,
                f"weights[{feature!r}]", "expected observed label weights")
        for tag, weight in row.items():
            require(type(weight) in (int, float) and abs(weight) <= max_weight,
                    f"weights[{feature!r}][{tag!r}]", "expected finite weight within training-update bound")
    return model
