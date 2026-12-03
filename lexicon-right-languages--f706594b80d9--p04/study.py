"""Paired suffix-inventory experiment. All measured indexes are written and reread."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

from automata import Index, encode, minimal, trie
from oracle import audit


def letters(i, width):
    digits = bytearray(b"a" * width)
    for position in reversed(range(width)):
        i, digit = divmod(i, 26)
        digits[position] += digit
    if i:
        raise ValueError("number exceeds fixed-width alphabet")
    return bytes(digits)


@dataclass
class Generated:
    words: list
    distinct_bundles: int
    selected_per_slot: int
    touched_stems: int
    changed_stems: int


def generate(stems=96, slots=6, families=8, seed=11, shuffle=0, density="dense"):
    if not 1 <= stems <= 26**4 or not 1 <= slots <= 26 or not 1 <= families <= min(stems, 676):
        raise ValueError("require 1..26^4 stems, 1..26 slots and 1..min(stems,676) families")
    if density not in ("dense", "spread") or not 0 <= shuffle <= 100:
        raise ValueError("invalid density or shuffle percentage")
    rng = random.Random(seed)
    labels = [i % families for i in range(stems)]
    rng.shuffle(labels)
    lanes = []
    touched = set()
    selected_per_slot = stems * shuffle // 100
    for _ in range(slots):
        # Always draw the full order so paired levels use the same chosen prefix.
        order = list(range(stems))
        rng.shuffle(order)
        # Independent sorting priorities give a uniform permutation of that prefix.
        priorities = list(range(stems))
        rng.shuffle(priorities)
        selected = order[:selected_per_slot]
        touched.update(selected)
        sources = sorted(selected, key=priorities.__getitem__)
        changed = labels.copy()
        for target, source in zip(selected, sources):
            changed[target] = labels[source]
        lanes.append(changed)
    words = []
    bundles = set()
    for i in range(stems):
        stem = letters(i, 4)
        if density == "spread":
            stem = stem[::-1]
        endings = tuple(letters(slot, 1) + letters(lane[i], 2) for slot, lane in enumerate(lanes))
        words.extend(stem + ending for ending in endings)
        bundles.add(endings)
    changed_stems = sum(any(lane[i] != labels[i] for lane in lanes) for i in range(stems))
    return Generated(sorted(words), len(bundles), selected_per_slot, len(touched), changed_stems)


def corpus(stems=96, slots=6, families=8, seed=11, shuffle=0, density="dense"):
    result = generate(stems, slots, families, seed, shuffle, density)
    return result.words, result.distinct_bundles


def measurements(words, directory):
    result = {}
    for name, builder in (("trie", trie), ("dfa", minimal)):
        path = directory / (name + ".lxr")
        path.write_bytes(encode(builder(words)))
        graph = Index(path.read_bytes())
        audit(graph, words, name == "dfa")
        result[name + "_states"] = len(graph.nodes)
        result[name + "_edges"] = graph.edge_count
        result[name + "_bytes"] = path.stat().st_size
        result[name + "_bytes_per_word"] = round(path.stat().st_size / len(words), 6)
    for quantity in ("states", "edges", "bytes"):
        result[quantity + "_saved_pct"] = round(
            100 * (1 - result["dfa_" + quantity] / result["trie_" + quantity]), 6)
    return result


def run():
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for seed in (11, 29, 47):
            for density in ("dense", "spread"):
                control_words, _ = corpus(seed=seed, density=density)
                control_suffix = Counter(w[4:] for w in control_words)
                control_prefix = Counter(w[:4] for w in control_words)
                for shuffle in (0, 25, 50, 75, 100):
                    actual = generate(seed=seed, density=density, shuffle=shuffle)
                    words = actual.words
                    if (Counter(w[4:] for w in words) != control_suffix or
                            Counter(w[:4] for w in words) != control_prefix or len(set(words)) != 576):
                        raise ValueError("unmatched corpus")
                    metrics = measurements(words, directory)
                    if shuffle == 0:
                        baseline = metrics["trie_bytes"]
                    if metrics["trie_bytes"] != baseline:
                        raise ValueError("unmatched trie size")
                    yield dict(seed=seed, density=density, shuffled_pct=shuffle, stems=96,
                               affix_slots=6, base_families=8, selected_per_slot=actual.selected_per_slot,
                               touched_stems=actual.touched_stems, changed_stems=actual.changed_stems,
                               changed_stems_pct=round(100 * actual.changed_stems / 96, 6),
                               distinct_bundles=actual.distinct_bundles,
                               distinct_words=len(words), bytes_per_key=7,
                               corpus_sha256=sha256(b"\n".join(words) + b"\n").hexdigest(), **metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=argparse.FileType("w", encoding="utf-8"), default=sys.stdout)
    args = parser.parse_args()
    rows = list(run())
    writer = csv.DictWriter(args.csv, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
