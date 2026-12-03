"""Line-oriented finite presentations and a trace-producing coset enumerator."""
from collections import deque
from pathlib import Path
import string


def word(text, generators):
    if text == "1":
        return ""
    if not text or any(ch not in generators + generators.upper() for ch in text):
        raise ValueError(f"invalid word {text!r}; use {generators}, uppercase inverses, or 1")
    return text


def read_pres(path):
    generators = None
    relators = []
    subgroup = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split("#", 1)[0].split()
        if not fields:
            continue
        directive, *args = fields
        if directive == "generators" and generators is None and args:
            if any(len(x) != 1 or x not in string.ascii_lowercase for x in args) or len(set(args)) != len(args):
                raise ValueError(f"line {number}: use distinct lowercase generator letters")
            generators = "".join(args)
        elif directive in ("relator", "subgroup") and generators and len(args) == 1:
            word(args[0], generators)
            (relators if directive == "relator" else subgroup).append(args[0])
        else:
            raise ValueError(f"line {number}: expected a generators line followed by relator/subgroup words")
    if not generators:
        raise ValueError("missing generators")
    return dict(generators=generators, relators=relators, subgroup=subgroup)


class LimitReached(Exception):
    """Never interrupt a pending coincidence queue."""


class Enumerator:
    def __init__(self, pres, limit):
        if limit < 1:
            raise ValueError("row limit must be at least 1")
        self.pres = pres
        self.limit = limit
        self.columns = "".join(ch + ch.upper() for ch in pres["generators"])
        self.parent = [0, 1]
        self.rows = [{}, {}]
        self.trace = []

    def root(self, row):
        while row != self.parent[row]:
            self.parent[row] = self.parent[self.parent[row]]
            row = self.parent[row]
        return row

    def follow(self, row, letter):
        row = self.root(row)
        target = self.rows[row].get(letter)
        if target is not None:
            return self.root(target)
        target = len(self.rows)
        if target > self.limit:
            raise LimitReached
        self.parent.append(target)
        self.rows.append({letter.swapcase(): row})
        self.rows[row][letter] = target
        self.trace.append(dict(op="define", source=row, letter=letter, new=target))
        return target

    def identify(self, a, b, reason):
        pending = deque([(a, b, reason)])
        while pending:
            a, b, why = pending.popleft()
            keep, drop = sorted((self.root(a), self.root(b)))
            if keep == drop:
                continue
            self.trace.append(dict(op="merge", keep=keep, drop=drop, reason=why))
            self.parent[drop] = keep
            for letter, target in self.rows[drop].items():
                other = self.rows[keep].get(letter)
                if other is None:
                    self.rows[keep][letter] = target
                else:
                    pending.append((target, other, dict(kind="column", source=keep, letter=letter)))
            self.rows[drop].clear()

    def scan(self, start, kind, number):
        text = self.pres[kind][number]
        row = start
        for letter in word(text, self.pres["generators"]):
            row = self.follow(row, letter)
        self.identify(start, row, dict(kind=kind, number=number, start=start))

    def run(self):
        closed = False
        try:
            for number in range(len(self.pres["subgroup"])):
                self.scan(1, "subgroup", number)
            row = 1
            while row < len(self.rows):
                if self.root(row) == row:
                    for number in range(len(self.pres["relators"])):
                        self.scan(row, "relators", number)
                    for letter in self.columns:
                        self.follow(row, letter)
                row += 1
            closed = True
        except LimitReached:
            pass
        ids = [row for row in range(1, len(self.rows)) if self.root(row) == row]
        compact = {old: new for new, old in enumerate(ids, 1)}
        table = [[compact[self.root(self.rows[old][ch])] if ch in self.rows[old] else None
                  for ch in self.columns] for old in ids]
        unknown = next((dict(row=i, letter=ch) for i, values in enumerate(table, 1)
                        for ch, value in zip(self.columns, values) if value is None), None)
        return dict(format="coset-press/1", presentation=self.pres, limit=self.limit,
                    status="closed" if closed else "partial", index=len(ids) if closed else None,
                    columns=self.columns, live_ids=ids, table=table, first_unknown=unknown, trace=self.trace)
