"""Character restoration with independently trained directional n-gram counts."""
import hashlib
import math
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import nsmallest

FORMAT = "lacuna-type/counts-v1"
ORDER = 3  # longest context, in Unicode code points
BEAM = 32
MASS = 3.0


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def counts(lines):
    table = defaultdict(Counter)
    for line in lines:
        for pos, char in enumerate(line):
            for size in range(min(ORDER, pos) + 1):
                table[line[pos-size:pos]][char] += 1
    return {context: dict(count) for context, count in table.items()}


def fit(corpus):
    lines = [line for line in corpus.splitlines() if line.strip()]
    if not lines:
        raise ValueError("training requires at least one nonblank line")
    return {"format": FORMAT, "order": ORDER, "corpus_sha256": digest(corpus),
            "lines": len(lines), "training_line_hashes": sorted({digest(x) for x in lines}),
            "forward": counts(lines), "reverse": counts(x[::-1] for x in lines)}


class Direction:
    def __init__(self, table):
        self.table = table
        self.totals = {key: sum(row.values()) for key, row in table.items()}
        uni = table[""]
        self.alphabet = sorted(uni)
        self.frequent = nsmallest(BEAM, uni, key=lambda c: (-uni[c], c))
        self.options = lru_cache(maxsize=1024)(self._options)

    def probability(self, char, ctx):
        uni = self.table[""]
        prob = (uni.get(char, 0) + 0.5) / (self.totals[""] + 0.5 * len(uni))
        for size in range(1, min(ORDER, len(ctx)) + 1):
            key = ctx[-size:]
            if key in self.table:
                prob = (self.table[key].get(char, 0) + MASS * prob) / (self.totals[key] + MASS)
        return prob

    def _options(self, ctx):
        # Outside this union every character receives only rescaled unigram mass.
        pool = set(self.frequent)
        for size in range(1, len(ctx) + 1):
            pool.update(self.table.get(ctx[-size:], {}))
        costs = [(char, math.log(self.probability(char, ctx))) for char in pool]
        return nsmallest(BEAM, costs, key=lambda item: (-item[1], item[0]))

    def beam(self, context, length):
        beam = [("", 0.0)]
        for _ in range(length):
            expanded = ((prefix + char, prev + step)
                        for prefix, prev in beam
                        for char, step in self.options((context + prefix)[-ORDER:]))
            beam = nsmallest(BEAM, expanded, key=lambda item: (-item[1], item[0]))
        return [term for term, _ in beam]

    def log_score(self, text, ctx):
        total = 0.0
        for char in text:
            total += math.log(self.probability(char, ctx))
            ctx = (ctx + char)[-ORDER:]
        return total


class Restorer:
    def __init__(self, data):
        if data["format"] != FORMAT or data["order"] != ORDER:
            raise ValueError("unsupported model format or context order")
        self.forward = Direction(data["forward"])
        self.reverse = Direction(data["reverse"])
        self.alphabet = self.forward.alphabet

    def rank(self, left, right, length, left_only=False):
        if not 1 <= length <= 8:
            raise ValueError("gap length must be 1–8 Unicode code points")
        left, right = left[-ORDER:], right[:ORDER][::-1]
        sources = defaultdict(list)
        if length == 1:
            sources.update((char, ["alphabet"]) for char in self.alphabet)
        else:
            for text in self.forward.beam(left, length):
                sources[text].append("left-beam")
            if not left_only:
                for text in self.reverse.beam(right, length):
                    sources[text[::-1]].append("right-beam")
        rows = []
        for term, origin in sources.items():
            fwd = self.forward.log_score(term, left)
            rev = self.reverse.log_score(term[::-1], right)
            score = fwd if left_only else (fwd + rev) / 2
            rows.append((score, term, origin, fwd, rev))
        rows.sort(key=lambda row: (-row[0], row[1]))
        best = rows[0][0]
        return [dict(text=term, delta_log=round(score-best, 5), source=origin,
                     left_log=round(fwd, 5), right_log=round(rev, 5))
                for score, term, origin, fwd, rev in rows[:5]]
