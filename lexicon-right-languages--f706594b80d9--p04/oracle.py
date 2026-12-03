"""Audit via materialized word sets, independently of the builder signatures."""
from collections import defaultdict


def residuals(words):
    by_prefix = defaultdict(set)
    by_prefix[b""]  # The start state exists even for an empty language.
    for word in words:
        for length in range(len(word) + 1):
            by_prefix[word[:length]].add(word[length:])
    return {frozenset(tails) for tails in by_prefix.values()}


def audit(index, words, require_minimal):
    expected = set(words)
    # Bound root enumeration by the size of the supplied specification.
    counts = []
    for final, links in index.nodes:
        counts.append(min(len(expected) + 1, int(final) + sum(counts[c] for c in links.values())))
    if counts[-1] != len(expected) or set(index.language()) != expected:
        raise ValueError("index accepts a different language")
    if not all(index.contains(word) for word in expected):
        raise ValueError("positive lookup failed")
    if any(index.contains(word + b"\x00") for word in expected if word + b"\x00" not in expected):
        raise ValueError("negative lookup failed")
    if require_minimal:
        families = {frozenset(index.language(state)) for state in range(len(index.nodes))}
        if families != residuals(expected) or len(families) != len(index.nodes):
            raise ValueError("state right languages differ from distinct input residuals")
    return len(expected)
