"""A small monotone conditional segment transducer. Only the standard library."""
import json
import math
import unicodedata
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from storage import atomic_text

FORMAT = "phoneme-post/1"
MAX_WORD = 48


def normalize(word):
    word = unicodedata.normalize("NFC", word.casefold())
    if not word.isalpha() or len(word) > MAX_WORD:
        raise ValueError(f"expected 1–{MAX_WORD} alphabetic characters: {word!r}")
    return word


def corpus(path):
    lexicon = defaultdict(set)
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        try:
            spelling, transcription = line.split("\t")
            word = normalize(spelling)
            phones = tuple(transcription.split())
            if not 1 <= len(phones) <= 256:
                raise ValueError("expected 1..256 space-delimited phonemes")
            lexicon[word].add(phones)
        except ValueError as exc:
            raise ValueError(f"{path}:{line_no}: {exc}") from exc
    if not lexicon:
        raise ValueError(f"{path}: empty corpus")
    return {w: sorted(lexicon[w]) for w in sorted(lexicon)}


def digest(lexicon):
    lines = [w + "\t" + " ".join(p) for w in lexicon for p in lexicon[w]]
    return sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def segments(word, inventory):
    return [[g for d in (1, 2) if i + d <= len(word)
             and (g := word[i:i+d]) in inventory] for i in range(len(word))]


def gate(g, max_graph):
    if max_graph == 1:
        return 1.0
    return 0.78 if len(g) == 1 else 0.22


def alignment(word, phones, edges, table, max_graph, forward=False):
    """Best path and optionally the sum over all paths for a fixed transcription."""
    n, m = len(word), len(phones)
    best = [[0.] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 1.
    total = [[0.] * (m + 1) for _ in range(n + 1)] if forward else None
    if forward:
        total[0][0] = 1.
    prev = {}
    for i, options in enumerate(edges):
        for j, mass in enumerate(best[i]):
            if not mass:
                continue
            for g in options:
                end = i + len(g)
                row = table[g]
                for k in range(j, min(m, j+2)+1):
                    p = phones[j:k]
                    weight = row.get(p, 0.) * gate(g, max_graph)
                    if not weight:
                        continue
                    if forward:
                        total[end][k] += total[i][j] * weight
                    if mass * weight > best[end][k]:
                        best[end][k] = mass * weight
                        prev[end, k] = (i, j, g, p)
    path = []
    i, j = n, m
    if best[i][j]:
        while i:
            i, j, g, p = prev[i, j]
            path.append((g, p))
    return list(reversed(path)), (total[n][m] if forward else best[n][m])


def rows(counts):
    return {g: {p: n / sum_count for p, n in row.items()}
            for g, row in counts.items() if (sum_count := sum(row.values()))}


def train(lexicon, max_graph=2, iterations=4, skip_unalignable=False):
    if max_graph not in (1, 2) or not 1 <= iterations <= 20:
        raise ValueError("max_graph must be 1 or 2 and iterations must be in 1..20")
    original = lexicon
    accepted = {}
    skipped = []
    for word, variants in lexicon.items():
        accepted[word] = [p for p in variants if len(p) <= 2 * len(word)]
        for p in variants:
            if p not in accepted[word]:
                if not skip_unalignable:
                    raise ValueError(f"too many phonemes for training word {word!r}; maximum is twice spelling length")
                skipped.append([word, list(p)])
    lexicon = {w: ps for w, ps in accepted.items() if ps}
    if not lexicon:
        raise ValueError("no alignable training pairs")
    inventory = set("".join(lexicon))
    if max_graph == 2:
        pairs = Counter(g for w in lexicon for g in set(w[i:i+2] for i in range(len(w)-1)))
        inventory.update(g for g, n in pairs.items() if n >= 3)
    examples = []
    prior = defaultdict(Counter)
    # Position-weighted cooccurrences create initial support without letter-sound rules.
    for w, variants in lexicon.items():
        edges = segments(w, inventory)
        for phones in variants:
            share = 1 / len(variants)
            examples.append((w, phones, edges, share))
            for i, options in enumerate(edges):
                for g in options:
                    middle = (i + len(g) / 2) * len(phones) / len(w)
                    for start in range(len(phones) + 1):
                        for size in range(min(2, len(phones)-start)+1):
                            p = phones[start:start+size]
                            offset = start + size / 2 - middle
                            bias = (0.08, 1.0, 0.09)[size]
                            prior[g][p] += share * bias * math.exp(-0.8 * offset**2)
    warm = rows(prior)
    table = warm
    trace = []
    for epoch in range(iterations):
        counts = defaultdict(Counter)
        log_best = 0.
        for word, phones, edges, share in examples:
            path, mass = alignment(word, phones, edges, table, max_graph)
            if not path:
                raise ValueError(f"training pair cannot be aligned: {word}")
            log_best += share * math.log(mass)
            for g, p in path:
                counts[g][p] += share
        trace.append({"iteration": epoch+1, "weighted_training_log_best": round(log_best, 5),
                      "used_types": sum(map(len, counts.values()))})
        # Keep weak initial support for re-alignment during training, then prune it on export.
        if epoch + 1 < iterations:
            for g, row in warm.items():
                for p, q in row.items():
                    counts[g][p] += 0.75 * q
        else:
            for g in inventory:
                if len(g) == 1 and g not in counts:
                    counts[g].update(warm[g])
        table = rows(counts)
    return {"format": FORMAT, "max_graph": max_graph, "train_digest": digest(original), "skipped": skipped,
            "train_words": list(original), "trace": trace,
            "rules": {g: [[list(p), q] for p, q in sorted(row.items())]
                      for g, row in sorted(table.items())}}


def load(weights):
    if weights.get("format") != FORMAT:
        raise ValueError("unrecognized model schema")
    table = {g: {tuple(p): q for p, q in row} for g, row in weights["rules"].items()}
    for g, row in table.items():
        if not row or not math.isclose(sum(row.values()), 1.) or any(
                not math.isfinite(q) or q <= 0 for q in row.values()):
            raise ValueError(f"invalid weights for {g}")
    return table, weights["max_graph"]


def partition(edges, max_graph):
    # Each conditional emission row sums to one, so only segment boundaries remain.
    z = [0.] * (len(edges)+1)
    z[0] = 1.
    for i, options in enumerate(edges):
        for g in options:
            z[i+len(g)] += z[i] * gate(g, max_graph)
    return z[-1]


def inspect_target(model, spelling, target):
    word = normalize(spelling)
    table, max_graph = model
    if not 1 <= len(target) <= 256:
        raise ValueError("expected 1..256 target phoneme tokens")
    unknown = sorted(set(word) - table.keys())
    if unknown:
        return {"word": word, "phones": list(target), "unknown_letters": unknown,
                "probability": None, "alignment": []}
    edges = segments(word, table)
    path, mass = alignment(word, tuple(target), edges, table, max_graph, forward=True)
    return {"word": word, "phones": list(target), "unknown_letters": [],
            "probability": mass / partition(edges, max_graph),
            "alignment": [[g, list(p)] for g, p in path]}


def decode(model, spelling, beam=24, top=3):
    if not 1 <= top <= beam <= 256:
        raise ValueError("require 1 <= top <= beam <= 256")
    word = normalize(spelling)
    table, max_graph = model
    unknown = sorted(set(word) - table.keys())
    if unknown:
        return {"word": word, "unknown_letters": unknown, "candidates": [], "other_mass": 1.}
    edges = segments(word, table)
    total_mass = partition(edges, max_graph)
    states = [defaultdict(float) for _ in range(len(word)+1)]
    states[0][()] = 1.
    for i, options in enumerate(edges):
        frontier = sorted(states[i].items(), key=lambda s: (-s[1], s[0]))[:beam]
        for g in options:
            end = i + len(g)
            for prefix, mass in frontier:
                for p, q in table[g].items():
                    states[end][prefix+p] += mass * gate(g, max_graph) * q
    # Search proposes output strings; independent forward rescoring fixes lost path mass.
    proposals = sorted(states[-1].items(), key=lambda s: (-s[1], s[0]))[:beam]
    candidates = []
    for phones, _ in proposals:
        path, mass = alignment(word, phones, edges, table, max_graph, forward=True)
        candidates.append({"phones": list(phones), "probability": mass / total_mass,
                           "alignment": [[g, list(p)] for g, p in path]})
    candidates.sort(key=lambda c: (-c["probability"], c["phones"]))
    candidates = candidates[:top]
    return {"word": word, "unknown_letters": [], "candidates": candidates,
            "other_mass": max(0., 1.-sum(c["probability"] for c in candidates))}


def save(path, value, *, create_only=False):
    with atomic_text(path, create_only=create_only) as output:
        json.dump(value, output, ensure_ascii=False, sort_keys=True, indent=2)
        output.write("\n")
