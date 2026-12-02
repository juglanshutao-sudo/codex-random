"""Count-based byte language models. No pretrained weights or detector dependencies."""
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
CORPUS = BASE / "corpus/messages.jsonl"
DEFAULT_MODEL = BASE / "model.json.gz"
FAMILIES = {
    "fr": ("utf-8", "cp1252", "iso8859-1"),
    "ru": ("utf-8", "cp1251", "koi8-r"),
    "ja": ("utf-8", "shift_jis", "euc_jp"),
    "zh_CN": ("utf-8", "gbk"),
}


def rows():
    return [json.loads(s) for s in CORPUS.read_text(encoding="utf-8").splitlines()]


def update(tables, data):
    a, b, c = tables
    a.update(data)
    b.update((x << 8) | y for x, y in zip(data, data[1:]))
    c.update((x << 16) | (y << 8) | z for x, y, z in zip(data, data[1:], data[2:]))


def train(records):
    samples = Counter()
    stats = defaultdict(lambda: [Counter(), Counter(), Counter()])
    digest = hashlib.sha256()
    for r in records:
        if r["split"] != "train":
            continue
        digest.update(json.dumps(r, sort_keys=True, ensure_ascii=False).encode() + b"\n")
        for enc in FAMILIES[r["lang"]]:
            try:
                data = r["text"].encode(enc)
            except UnicodeEncodeError:
                continue
            name = r["lang"] + "/" + enc
            update(stats[name], data)
            samples[name] += 1
    if not samples:
        raise ValueError("训练集为空")
    return {"version": 1, "train_sha256": digest.hexdigest(), "samples": dict(samples), "counts": dict(stats)}


def save(raw, path):
    payload = json.dumps(raw, separators=(",", ":"), sort_keys=True).encode()
    path.write_bytes(gzip.compress(payload, mtime=0))


class Profile:
    def __init__(self, name, counts):
        self.lang, self.enc = name.split("/")
        self.tables = [{int(k): v for k, v in table.items()} for table in counts]
        uni, bi, tri = self.tables
        self.base = [(uni.get(i, 0) + .5) / (sum(uni.values()) + 128) for i in range(256)]
        self.contexts = []
        for table in [bi, tri]:
            total = Counter()
            for k, v in table.items():
                total[k >> 8] += v
            self.contexts.append(total)
        self.order = 3

    def bits(self, data):
        _, bi, tri = self.tables
        prev, prev2 = self.contexts
        ctx = 0
        for i, byte in enumerate(data):
            prob = self.base[byte]
            if self.order >= 2 and i:
                prob = (bi.get(((ctx & 255) << 8) | byte, 0) + 8 * prob) / (prev[ctx & 255] + 8)
            if self.order >= 3 and i >= 2:
                prob = (tri.get((ctx << 8) | byte, 0) + 12 * prob) / (prev2[ctx] + 12)
            yield -math.log2(prob)
            ctx = ((ctx << 8) | byte) & 65535


def load(path=DEFAULT_MODEL):
    raw = json.loads(gzip.decompress(Path(path).read_bytes()))
    if raw["version"] != 1:
        raise ValueError("模型版本不兼容")
    return [Profile(name, counts) for name, counts in sorted(raw["counts"].items())]
