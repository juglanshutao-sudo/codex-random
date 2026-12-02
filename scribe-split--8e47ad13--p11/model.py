"""Character language models and exact first-order sequence decoding."""
import math
import unicodedata
from collections import Counter, defaultdict

UNKNOWN = "\x00"


def normalize(text):
    if UNKNOWN in text:
        raise ValueError("NUL is reserved for out-of-vocabulary characters")
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def train(documents, order=3):
    if not 1 <= order <= 5:
        raise ValueError("order must be 1 through 5")
    models = defaultdict(lambda: [defaultdict(Counter) for _ in range(order)])
    vocab = set()
    ids = set()
    fingerprints = set()
    for doc in documents:
        author, ident = doc["author"], doc["id"]
        if not isinstance(author, str) or not author.strip() or not isinstance(ident, str) or not ident.strip():
            raise ValueError("author and id must be nonempty strings")
        if author.strip() == "?":
            raise ValueError("'?' is reserved for unresolved editorial judgments")
        if ident in ids:
            raise ValueError("duplicate document id: " + ident)
        ids.add(ident)
        if not isinstance(doc["paragraphs"], list) or not doc["paragraphs"]:
            raise ValueError("expected nonempty paragraph list")
        paragraphs = [normalize(p) for p in doc["paragraphs"]]
        if any(not p for p in paragraphs):
            raise ValueError("empty paragraph in " + ident)
        fingerprint = fingerprint_doc(paragraphs)
        if fingerprint in fingerprints:
            raise ValueError("duplicate document text in training")
        fingerprints.add(fingerprint)
        for paragraph in paragraphs:
            vocab.update(paragraph)
            for pos, ch in enumerate(paragraph):
                for width in range(min(pos, order-1)+1):
                    models[author][width][paragraph[pos-width:pos]][ch] += 1
    if len(models) < 2:
        raise ValueError("at least two authors are required")
    return {"format": "scribe-model-1", "order": order, "vocab": sorted(vocab),
            "counts": dict(models), "documents": sorted(ids), "fingerprints": sorted(fingerprints)}


def fingerprint_doc(paragraphs):
    from hashlib import sha256
    return sha256("\n\n".join(normalize(p) for p in paragraphs).encode()).hexdigest()


class Scorer:
    def __init__(self, model):
        if "?" in model["counts"]:
            raise ValueError("model contains reserved author '?'; rename that author and retrain")
        self.authors = sorted(model["counts"])
        self.vocab = set(model["vocab"])
        self.counts = model["counts"]
        self.totals = {a: [{ctx: sum(dist.values()) for ctx, dist in layer.items()}
                           for layer in self.counts[a]] for a in self.authors}

    def row(self, paragraph):
        para = normalize(paragraph)
        if not para:
            raise ValueError("empty paragraph")
        text = "".join(ch if ch in self.vocab else UNKNOWN for ch in para)
        result = {}
        for author in self.authors:
            counts, totals = self.counts[author], self.totals[author]
            total = 0.0
            for i, ch in enumerate(text):
                p = (counts[0][""].get(ch, 0) + 0.5) / (totals[0][""] + 0.5*(1+len(self.vocab)))
                for width in range(1, min(i+1, len(counts))):
                    ctx = text[i-width:i]
                    p = (counts[width].get(ctx, {}).get(ch, 0) + 8*p) / (totals[width].get(ctx, 0)+8)
                total += math.log(p)
            result[author] = total
        return result


def forward(rows, penalty):
    """Best score for each possible final author at each prefix."""
    scores = [rows[0].copy()]
    parents = []
    for row in rows[1:]:
        previous = scores[-1]
        back = {}
        cell = {}
        for author in row:
            options = {a: v - (penalty if a != author else 0) for a,v in previous.items()}
            winner = max(options, key=options.get)
            back[author] = winner
            cell[author] = options[winner] + row[author]
        scores.append(cell)
        parents.append(back)
    return scores, parents


def validate_path_input(rows, penalty):
    if not rows or not math.isfinite(penalty) or penalty < 0:
        raise ValueError("need paragraphs and a finite nonnegative change cost")


def trace(scores, parents):
    last = scores[-1]
    path = [max(last, key=last.get)]
    for back in reversed(parents):
        path.append(back[path[-1]])
    return list(reversed(path))


def decode(rows, penalty):
    validate_path_input(rows, penalty)
    return trace(*forward(rows, penalty))


def review_path(rows, penalty):
    """Penalty for forcing another author at i, allowing every other label to change."""
    validate_path_input(rows, penalty)
    left, parents = forward(rows, penalty)
    right, _ = forward(rows[::-1], penalty)
    path = trace(left, parents)
    gaps = []
    for i,(row,chosen) in enumerate(zip(rows,path)):
        constrained = {a:left[i][a] + right[-1-i][a] - row[a] for a in row}
        other = max((a for a in row if a != chosen),key=constrained.get)
        gaps.append((other,max(0.0,constrained[chosen]-constrained[other])))
    return path, gaps
