"""Fit a smoothed categorical word-bank model from split, author-labelled lines."""
from collections import Counter
from copy import deepcopy
from math import log
import re

from manuscript import keys, options, require, single_line, validate


def tokenize(text):
    return tuple(re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text.casefold()))


def fit(source, corpus):
    keys(corpus, ("bank", "train", "holdout"))
    bank = corpus["bank"]
    require(isinstance(bank, str) and bank in source["lexicon"], "corpus bank is not in the lexicon")
    entries = source["lexicon"][bank]
    phrases = [tokenize(e["text"]) for e in entries]
    require(all(phrases) and len(set(phrases)) == len(phrases),
            "fit requires distinct tokenized entries in this bank")
    seen = set()

    def observe(lines):
        options(lines, 512, "corpus split")
        counts = Counter()
        for text in lines:
            require(single_line(text, 500), "corpus examples must be single printable lines")
            words = tokenize(text)
            require(words not in seen, "duplicate line within or across corpus splits")
            seen.add(words)
            matches = [i for i, phrase in enumerate(phrases)
                       for j in range(len(words) - len(phrase) + 1)
                       if words[j:j + len(phrase)] == phrase]
            require(len(matches) == 1, f"need one identifiable {bank} example in {text!r}")
            counts[matches[0]] += 1
        return counts

    training = observe(corpus["train"])
    holdout = observe(corpus["holdout"])
    prior = [e["weight"] for e in entries]
    fitted = [n + training[i] for i, n in enumerate(prior)]
    def mean_loss(weights):
        total = sum(weights)
        return -sum(n * log(weights[i] / total) for i, n in holdout.items()) / sum(holdout.values())
    result = deepcopy(source)
    for entry, n in zip(result["lexicon"][bank], fitted):
        entry["weight"] = n
    validate(result)
    return result, {"bank": bank, "train_lines": sum(training.values()),
                    "holdout_lines": sum(holdout.values()),
                    "heldout_nats_per_choice": {"before": mean_loss(prior), "after": mean_loss(fitted)},
                    "entries": [{"text": e["text"], "prior": prior[i], "training_observations": training[i],
                                 "posterior": fitted[i]} for i, e in enumerate(entries)]}
