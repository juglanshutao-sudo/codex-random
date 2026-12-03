"""Independent checker: retain every definition edge and explicitly partition its endpoints."""
from collections import defaultdict
import string


def require(condition, message):
    if not condition:
        raise ValueError(message)


def positive_id(value):
    return type(value) is int and value > 0


class Ledger:
    def __init__(self, presentation):
        self.p = presentation
        self.gen = presentation["generators"]
        require(isinstance(self.gen, str) and self.gen and len(set(self.gen)) == len(self.gen)
                and all(x in string.ascii_lowercase for x in self.gen), "invalid generator alphabet")
        self.columns = "".join(x + x.upper() for x in self.gen)
        for key in ("relators", "subgroup"):
            require(isinstance(self.p[key], list), f"invalid {key}")
            for w in self.p[key]:
                require(isinstance(w, str) and w and (w == "1" or all(c in self.columns for c in w)),
                        f"invalid word in {key}")
        self.labels = {1: 1}
        self.edges = []

    def quotient(self):
        arrows = defaultdict(set)
        for a, x, b in self.edges:
            i, j = self.labels[a], self.labels[b]
            arrows[i, x].add(j)
            arrows[j, x.swapcase()].add(i)
        return arrows

    def live(self, row):
        return positive_id(row) and self.labels.get(row) == row

    @staticmethod
    def advance(arrows, start, w):
        row = start
        for ch in "" if w == "1" else w:
            targets = arrows.get((row, ch), set())
            require(len(targets) == 1, "scan requires a unique defined arrow")
            row = next(iter(targets))
        return row

    def apply(self, event):
        arrows = self.quotient()
        if event["op"] == "define":
            a, x, b = event["source"], event["letter"], event["new"]
            require(self.live(a) and positive_id(b) and b == len(self.labels) + 1, "invalid fresh row")
            require(type(x) is str and len(x) == 1 and x in self.columns and not arrows[a, x],
                    "definition must fill an unknown transition")
            self.labels[b] = b
            self.edges.append((a, x, b))
            return
        require(event["op"] == "merge", "unknown operation")
        keep, drop, reason = event["keep"], event["drop"], event["reason"]
        require(self.live(keep) and self.live(drop) and keep < drop, "merge must name two live rows")
        kind = reason["kind"]
        if kind == "column":
            a, x = reason["source"], reason["letter"]
            require(positive_id(a) and a in self.labels and type(x) is str and len(x) == 1 and x in self.columns,
                    "invalid congruence witness")
            require({keep, drop} <= arrows[self.labels[a], x], "column does not force the claimed merge")
        else:
            require(kind in ("subgroup", "relators"), "invalid equation type")
            n, start = reason["number"], reason["start"]
            require(type(n) is int and 0 <= n < len(self.p[kind]) and positive_id(start)
                    and start in self.labels, "invalid equation reference")
            start = self.labels[start]
            require(kind != "subgroup" or start == 1, "subgroup word applied away from base")
            end = self.advance(arrows, start, self.p[kind][n])
            require({start, end} == {keep, drop}, "equation does not force the claimed merge")
        for raw, label in self.labels.items():
            if label == drop:
                self.labels[raw] = keep

    def display(self):
        arrows = self.quotient()
        return {row: {ch: sorted(arrows[row, ch]) for ch in self.columns}
                for row in sorted(set(self.labels.values()))}


def replay(archive, steps=None):
    require(archive["format"] == "coset-press/1", "unsupported archive format")
    ledger = Ledger(archive["presentation"])
    require(isinstance(archive["trace"], list), "trace must be a list")
    count = len(archive["trace"]) if steps is None else steps
    require(type(count) is int and 0 <= count <= len(archive["trace"]), "step outside trace")
    for i, event in enumerate(archive["trace"][:count], 1):
        try:
            ledger.apply(event)
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise ValueError(f"step {i}: {error}") from error
    return ledger


def verify(a):
    ledger = replay(a)
    ids = sorted(set(ledger.labels.values()))
    arrows = ledger.quotient()
    require(isinstance(a["live_ids"], list) and all(positive_id(i) for i in a["live_ids"])
            and a["columns"] == ledger.columns and a["live_ids"] == ids, "row/column mapping differs from history")
    compact = {raw: i for i, raw in enumerate(ids, 1)}
    table, unknown = [], None
    for i in ids:
        row = []
        for x in ledger.columns:
            choices = arrows.get((i, x), set())
            require(len(choices) <= 1, "pending column conflict")
            target = compact[next(iter(choices))] if choices else None
            row.append(target)
            if target is None and unknown is None:
                unknown = dict(row=compact[i], letter=x)
        table.append(row)
    require(isinstance(a["table"], list) and all(isinstance(row, list) and
            all(target is None or positive_id(target) for target in row) for row in a["table"]),
            "table contains invalid row numbers")
    require(a["table"] == table and a["first_unknown"] == unknown, "table/frontier differs from history")
    if unknown:
        require(positive_id(a["first_unknown"]["row"]), "frontier contains invalid row number")
    require(positive_id(a["limit"]) and len(ledger.labels) <= a["limit"], "invalid allocation bound")
    if a["status"] == "partial":
        require(unknown and a["index"] is None and len(ledger.labels) == a["limit"], "invalid partial result")
    else:
        require(a["status"] == "closed" and positive_id(a["index"]) and a["index"] == len(ids) and not unknown, "invalid closed result")
        for i in ids:
            for w in ledger.p["relators"]:
                require(ledger.advance(arrows, i, w) == i, "relator does not close")
        for w in ledger.p["subgroup"]:
            require(ledger.advance(arrows, 1, w) == 1, "subgroup word does not fix base")
    return ledger
