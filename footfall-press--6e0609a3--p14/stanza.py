"""Condition the whole stanza jointly on meter and its author's rhyme scheme."""
from decimal import Decimal
from functools import cache
from hashlib import shake_256
from itertools import combinations
from math import prod

from inside import LineChart
from manuscript import fingerprint, require, validate


def exact_number(n):
    # Decimal(int) keeps even very large ticket totals exactly representable in JSON strings.
    return str(Decimal(n))


def assignment_counter(groups):
    """Exact mass for a suffix of groups with some rhyme families reserved."""
    @cache
    def remaining(group, used):
        if group == len(groups):
            return 1
        return sum(local * remaining(group + 1, used | (1 << f))
                   for f, local in enumerate(groups[group])
                   if local and not (used & (1 << f)))
    return remaining


class Stanza:
    def __init__(self, source):
        self.families = validate(source)
        self.source = source
        self.scheme = source["form"]["scheme"]
        self.labels = tuple(dict.fromkeys(self.scheme))
        self.lines = source["form"]["lines"]
        charts = {}
        self.charts = []
        for line in self.lines:
            key = line["root"], line["meter"]
            if key not in charts:
                charts[key] = LineChart(source, *key)
            self.charts.append(charts[key])
        self.line_mass = [
            [chart.total(fam) for fam in self.families] for chart in self.charts
        ]
        self.positions = [[i for i, x in enumerate(self.scheme) if x == label]
                          for label in self.labels]
        self.group_mass = [
            [prod(self.line_mass[i][f] for i in indices) for f in range(len(self.families))]
            for indices in self.positions
        ]
        self.remaining = assignment_counter(self.group_mass)
        self.mass = self.remaining(0, 0)

    def reason(self):
        for i, counts in enumerate(self.line_mass):
            if not any(counts):
                return f"line {i + 1} ({self.lines[i]['root']}, {self.lines[i]['meter']}) has no rhymed completion"
        for g, counts in enumerate(self.group_mass):
            if not any(counts):
                pos = ", ".join(str(i + 1) for i in self.positions[g])
                return f"scheme {self.labels[g]}: lines {pos} have no common rhyme family"
        # Hall's condition names an actual conflicting subset of letters.
        for size in range(2, len(self.labels) + 1):
            for groups in combinations(range(len(self.labels)), size):
                feasible = [fam for f, fam in enumerate(self.families)
                            if any(self.group_mass[g][f] for g in groups)]
                if len(feasible) < size:
                    letters = "".join(self.labels[g] for g in groups)
                    return f"scheme letters {letters} need {size} distinct families but share only {feasible}"
        return None

    def inspect(self):
        return {"title": self.source["title"], "source_sha256": fingerprint(self.source),
                "scheme": self.scheme, "mass": exact_number(self.mass), "reason": self.reason(),
                "lines": [{**line, "label": self.scheme[i],
                           "family_mass": {fam: exact_number(n) for fam, n in zip(self.families, counts) if n}}
                          for i, (line, counts) in enumerate(zip(self.lines, self.line_mass))]}

    def unrank(self, rank):
        require(0 <= rank < self.mass, f"stanza rank outside mass {exact_number(self.mass)}")
        original = rank
        used = 0
        output = [None] * len(self.lines)
        for g, indices in enumerate(self.positions):
            for f, local in enumerate(self.group_mass[g]):
                bit = 1 << f
                if not local or used & bit:
                    continue
                after = self.remaining(g + 1, used | bit)
                branch = local * after
                if rank >= branch:
                    rank -= branch
                    continue
                group_rank, rank = divmod(rank, after)
                family = self.families[f]
                for i in reversed(indices):
                    group_rank, line_rank = divmod(group_rank, self.line_mass[i][f])
                    line = self.charts[i].unrank(family, line_rank)
                    phrase = " ".join(w["text"] for w in line["words"])
                    output[i] = {**line, "text": phrase[:1].upper() + phrase[1:],
                                 "meter": self.lines[i]["meter"], "label": self.scheme[i],
                                 "rhyme": family}
                used |= bit
                break
        return {"rank": exact_number(original), "lines": output}


def ticket(seed, index, total):
    # Rejection is only on random bits to remove modulo bias. No verse is discarded.
    bits = (total - 1).bit_length()
    if bits == 0:
        return 0
    attempt = 0
    while True:
        prefix = f"footfall-v1/{index}/{attempt}/".encode("ascii")
        raw = shake_256(prefix + seed.encode("utf-8")).digest((bits + 7) // 8)
        n = int.from_bytes(raw, "big") >> ((8 - bits % 8) % 8)
        if n < total:
            return n
        attempt += 1


def compose(stanza, seed, count):
    require(type(count) is int and 1 <= count <= 64, "count must be 1..64")
    require(isinstance(seed, str) and seed.isprintable() and 1 <= len(seed) <= 120,
            "seed must be 1..120 printable characters")
    require(stanza.mass > 0, f"impossible form: {stanza.reason()}")
    return {"format": "footfall-1", "title": stanza.source["title"],
            "source_sha256": fingerprint(stanza.source), "seed": seed, "count": count,
            "stanza_mass": exact_number(stanza.mass),
            "poems": [stanza.unrank(ticket(seed, i, stanza.mass)) for i in range(count)]}
