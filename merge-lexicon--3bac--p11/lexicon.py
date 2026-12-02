"""Deterministic word-bounded byte-pair training and replay."""
from collections import Counter
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import tempfile

SPACE = b" \t\n\r\v\f"
PIECES = re.compile(rb"[^ \t\n\r\v\f]+|[ \t\n\r\v\f]")
FORMAT = "merge-lexicon/1"
BOUNDARY = "ascii-whitespace-singletons"
MAX_RULES = 8192
MAX_TOKEN_BYTES = 1024
MODEL_LIMIT = 2 * 1024 * 1024


@dataclass(frozen=True)
class Rule:
    left: int
    right: int
    adjacent: int
    replacements: int


@dataclass(frozen=True)
class Span:
    token: int
    start: int
    end: int


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def atomic_write(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = Path(temp.name)
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


class Model:
    def __init__(self, rules):
        self.rules = tuple(rules)
        self.payload = [bytes([b]) for b in range(256)]
        if len(self.rules) > MAX_RULES:
            raise ValueError("too many rules")
        pairs = set()
        for rank, rule in enumerate(self.rules):
            pair = rule.left, rule.right
            if not all(integer(token, 0, 255 + rank) for token in pair):
                raise ValueError(f"rule {rank} has invalid operand")
            if pair in pairs or any(token in SPACE for token in pair if token < 256):
                raise ValueError(f"rule {rank} repeats a pair or crosses whitespace")
            if not (type(rule.adjacent) is int and type(rule.replacements) is int
                    and 1 <= rule.replacements <= rule.adjacent <= 2 * rule.replacements):
                raise ValueError(f"rule {rank} has inconsistent counts")
            if rule.left != rule.right and rule.adjacent != rule.replacements:
                raise ValueError(f"rule {rank} has impossible overlap")
            payload = self.payload[rule.left] + self.payload[rule.right]
            if len(payload) > MAX_TOKEN_BYTES:
                raise ValueError(f"rule {rank} exceeds the token length limit")
            pairs.add(pair)
            self.payload.append(payload)

    def save(self, path):
        record = {"format": FORMAT, "boundary": BOUNDARY,
                  "rules": [asdict(rule) for rule in self.rules]}
        atomic_write(path, (json.dumps(record, indent=2) + "\n").encode())

    @classmethod
    def load(cls, path):
        with Path(path).open("rb") as source:
            data = source.read(MODEL_LIMIT + 1)
        if len(data) > MODEL_LIMIT:
            raise ValueError("oversized model file")
        try:
            obj = json.loads(data, object_pairs_hook=unique_object)
        except RecursionError:
            raise ValueError("model JSON nesting is too deep") from None
        if (type(obj) is not dict or set(obj) != {"format", "boundary", "rules"}
                or obj["format"] != FORMAT or obj["boundary"] != BOUNDARY):
            raise ValueError("unrecognized model format or boundary policy")
        rows = obj["rules"]
        if type(rows) is not list or len(rows) > MAX_RULES:
            raise ValueError("invalid rule list")
        for row in rows:
            if type(row) is not dict or set(row) != {"left", "right", "adjacent", "replacements"}:
                raise ValueError("malformed rule")
        return cls(Rule(**row) for row in rows)

    def encode(self, data):
        result = []
        for match in PIECES.finditer(data):
            ids = list(match.group())
            for rank, rule in enumerate(self.rules):
                if len(ids) < 2:
                    break
                ids = replace_pair(ids, (rule.left, rule.right), 256 + rank)
            start = match.start()
            for token in ids:
                end = start + len(self.payload[token])
                result.append(Span(token, start, end))
                start = end
        return result

    def decode(self, ids):
        if type(ids) is not list or any(not integer(i, 0, len(self.payload) - 1) for i in ids):
            raise ValueError("expected a JSON array of in-vocabulary integer IDs")
        return b"".join(self.payload[i] for i in ids)

    def explain(self, data):
        """Each merged node gives its operand IDs and their absolute byte boundary."""
        tokens = []
        for span in self.encode(data):
            stack = [span]
            lineage = []
            while stack:
                node = stack.pop()
                if node.token < 256:
                    continue
                rank = node.token - 256
                rule = self.rules[rank]
                mid = node.start + len(self.payload[rule.left])
                lineage.append({"rank": rank, "token": node.token, "start": node.start,
                                "split": mid, "end": node.end, **asdict(rule)})
                stack.extend([Span(rule.right, mid, node.end), Span(rule.left, node.start, mid)])
            payload = self.payload[span.token]
            try:
                label = payload.decode("utf-8")
            except UnicodeDecodeError:
                label = None
            tokens.append({**asdict(span), "hex": payload.hex(), "text": label, "lineage": lineage})
        return tokens


def replace_pair(ids, pair, token):
    out = []
    i = 0
    while i < len(ids):
        if i + 1 < len(ids) and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            out.append(token)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


def train(documents, merges, min_count=2):
    if not integer(merges, 0, MAX_RULES) or type(min_count) is not int or min_count < 1:
        raise ValueError(f"merges must be 0..{MAX_RULES} and min-count must be positive")
    words = Counter()
    for data in documents:
        words.update(match.group() for match in PIECES.finditer(data) if len(match.group()) >= 2)
    sequences = [(list(word), weight) for word, weight in words.items()]
    lengths = [1] * 256
    rules = []
    for rank in range(merges):
        counts = Counter()
        for ids, weight in sequences:
            for a, b in zip(ids, ids[1:]):
                if lengths[a] + lengths[b] <= MAX_TOKEN_BYTES:
                    counts[a, b] += weight
        if not counts:
            break
        pair = min(counts, key=lambda p: (-counts[p], p))
        if counts[pair] < min_count:
            break
        replacements = 0
        for idx, (ids, weight) in enumerate(sequences):
            after = replace_pair(ids, pair, 256 + rank)
            replacements += (len(ids) - len(after)) * weight
            sequences[idx] = after, weight
        rules.append(Rule(*pair, counts[pair], replacements))
        lengths.append(lengths[pair[0]] + lengths[pair[1]])
    return Model(rules)
