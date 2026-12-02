"""Exact weighted derivations of one line, indexed by stress span and final rhyme."""
from functools import cache


class LineChart:
    def __init__(self, source, root, meter):
        self.rules = source["grammar"]
        self.words = source["lexicon"]
        self.root = root
        self.meter = meter
        # Per-chart caches can be collected when the author changes the source.
        self.symbol_mass = cache(self._symbol_mass)
        self.sequence_mass = cache(self._sequence_mass)

    def entries(self, name, start, end, rhyme):
        for index, entry in enumerate(self.words[name]):
            if entry["stress"] == self.meter[start:end] and (
                rhyme is None or entry.get("rhyme") == rhyme
            ):
                yield index, entry

    def _symbol_mass(self, name, start, end, rhyme):
        if name in self.words:
            return sum(e["weight"] for _, e in self.entries(name, start, end, rhyme))
        return sum(
            rule["weight"] * self.sequence_mass(tuple(rule["symbols"]), start, end, rhyme)
            for rule in self.rules[name]
        )

    def splits(self, symbols, start, end, rhyme):
        # Every symbol consumes at least one syllable. Only the final child
        # inherits the end-rhyme filter.
        head, tail = symbols[0], symbols[1:]
        for middle in range(start + 1, end - len(tail) + 1):
            left = self.symbol_mass(head, start, middle, None)
            if left:
                right = self.sequence_mass(tail, middle, end, rhyme)
                if right:
                    yield middle, left, right

    def _sequence_mass(self, symbols, start, end, rhyme):
        if len(symbols) > end - start:
            return 0
        if len(symbols) == 1:
            return self.symbol_mass(symbols[0], start, end, rhyme)
        return sum(a * b for _, a, b in self.splits(symbols, start, end, rhyme))

    def total(self, rhyme):
        return self.symbol_mass(self.root, 0, len(self.meter), rhyme)

    def unrank(self, rhyme, rank):
        total = self.total(rhyme)
        if not 0 <= rank < total:
            raise ValueError(f"line rank {rank} outside mass {total}")
        trace, words = [], []

        def visit_symbol(name, start, end, family, ticket):
            if name in self.words:
                for i, entry in self.entries(name, start, end, family):
                    if ticket < entry["weight"]:
                        words.append({"bank": name, "entry": i, "text": entry["text"],
                                      "stress": entry["stress"]})
                        return
                    ticket -= entry["weight"]
            else:
                for i, rule in enumerate(self.rules[name]):
                    seq = tuple(rule["symbols"])
                    body = self.sequence_mass(seq, start, end, family)
                    mass = rule["weight"] * body
                    if ticket < mass:
                        trace.append({"rule": name, "choice": i, "span": [start, end],
                                      "branch_mass": str(mass)})
                        visit_sequence(seq, start, end, family, ticket % body)
                        return
                    ticket -= mass
            raise AssertionError("unreachable symbol rank")

        def visit_sequence(symbols, start, end, family, ticket):
            if len(symbols) == 1:
                visit_symbol(symbols[0], start, end, family, ticket)
                return
            for middle, left, right in self.splits(symbols, start, end, family):
                if ticket < left * right:
                    head_rank, tail_rank = divmod(ticket, right)
                    visit_symbol(symbols[0], start, middle, None, head_rank)
                    visit_sequence(symbols[1:], middle, end, family, tail_rank)
                    return
                ticket -= left * right
            raise AssertionError("unreachable split rank")

        visit_symbol(self.root, 0, len(self.meter), rhyme, rank)
        return {"words": words, "trace": trace, "rank": str(rank), "mass": str(total)}
