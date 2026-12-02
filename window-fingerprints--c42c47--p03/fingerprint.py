"""Exact local-anchor selection and occurrence accounting for normalized text."""
import hashlib
import unicodedata
from collections import defaultdict, deque
from dataclasses import dataclass

METHODS = ("winnow", "threshold", "periodic", "all")


def tokenize(text):
    """NFC and casefold, one common Han character per token, other words as runs."""
    words = []
    run = []
    normalized = unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
    for char in normalized:
        value = ord(char)
        han = 0x3400 <= value <= 0x9FFF or 0x20000 <= value <= 0x323AF
        if not han and (char.isalnum() or char == "_" or unicodedata.category(char).startswith("M")):
            run.append(char)
            continue
        if run:
            words.append("".join(run))
            run.clear()
        if not char.isspace():
            words.append(char)
    if run:
        words.append("".join(run))
    return tuple(words)


def digest(gram, bits):
    """Length-prefix UTF-8 fields. Use low bits of a stable 64-bit digest."""
    stream = hashlib.blake2b(digest_size=8, person=b"text-anchor-v1")
    for token in gram:
        encoded = token.encode("utf-8")
        stream.update(len(encoded).to_bytes(4, "big"))
        stream.update(encoded)
    return int.from_bytes(stream.digest(), "big") & ((1 << bits) - 1)


def winners(values, w):
    q = deque()
    for i, value in enumerate(values):
        if q and q[0] <= i - w:
            q.popleft()
        while q and values[q[-1]] >= value:
            q.pop()
        q.append(i)
        if i + 1 >= w:
            yield q[0]


@dataclass
class Index:
    tokens: tuple
    grams: list
    hashes: list
    windows: list
    selected: list


def index(tokens, k, w, bits=64, method="winnow"):
    if k < 1 or w < 1 or not 1 <= bits <= 64 or method not in METHODS:
        raise ValueError("require k,w >= 1, 1 <= bits <= 64 and a known method")
    tokens = tuple(tokens)
    grams = [tokens[i:i+k] for i in range(len(tokens)-k+1)]
    hashes = [digest(g, bits) for g in grams]
    windows = list(winners(hashes, w)) if method == "winnow" else []
    if method == "winnow":
        selected = [p for i, p in enumerate(windows) if i == 0 or windows[i-1] != p]
    elif method == "threshold":
        selected = [i for i, h in enumerate(hashes) if h * (w+1) < 2 * (1 << bits)]
    elif method == "periodic":
        selected = [i for i in range(len(grams)) if (2*i) % (w+1) < 2]
    else:
        selected = list(range(len(grams)))
    return Index(tokens, grams, hashes, windows, selected)


def match(a, b, limit=10):
    """Count all position pairs by bucket multiplicity, with bounded examples."""
    def buckets(idx):
        table = defaultdict(lambda: defaultdict(list))
        for pos in idx.selected:
            table[idx.hashes[pos]][idx.grams[pos]].append(pos)
        return table
    left, right = buckets(a), buckets(b)
    candidates = verified = 0
    examples, collisions = [], []
    for h, items in left.items():
        if h not in right:
            continue
        others = right[h]
        candidates += sum(map(len, items.values())) * sum(map(len, others.values()))
        for gram, source in items.items():
            dest = others.get(gram, [])
            verified += len(source) * len(dest)
            if len(examples) < limit:
                for u in source:
                    for v in dest[:limit-len(examples)]:
                        examples.append((u, v, gram))
                    if len(examples) == limit or not dest:
                        break
            if len(collisions) < limit:
                other = next((g for g in others if g != gram), None)
                if other is not None:
                    collisions.append((source[0], others[other][0], gram, other))
    return dict(candidates=candidates, verified=verified, false_collisions=candidates-verified,
                examples=examples, collision_examples=collisions)


def aligned(a, b, start_a, start_b, length, k):
    """Offsets whose k-grams lie entirely inside both nominated spans."""
    offsets = {p-start_b for p in b.selected if start_b <= p <= start_b+length-k}
    return [p-start_a for p in a.selected if start_a <= p <= start_a+length-k
            and p-start_a in offsets and a.grams[p] == b.grams[start_b+p-start_a]]
