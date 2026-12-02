"""Random access to lexicographically ordered, distinct multiset permutations."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from math import comb
from collections.abc import Iterable


def symbols(sequence: Iterable[str]) -> tuple[str, ...]:
    result = tuple(sequence)
    if any(not isinstance(token, str) or not token for token in result):
        raise ValueError("each token must be a nonempty string")
    return result


class Counts:
    """Mutable Fenwick tree of remaining symbol multiplicities."""
    def __init__(self, counts):
        self.tree = [0, *counts]
        for i in range(1, len(self.tree)):
            parent = i + (i & -i)
            if parent < len(self.tree):
                self.tree[parent] += self.tree[i]

    def before(self, pos):
        total = 0
        while pos:
            total += self.tree[pos]
            pos -= pos & -pos
        return total

    def remove(self, pos):
        i = pos + 1
        while i < len(self.tree):
            self.tree[i] -= 1
            i += i & -i

    def select(self, occurrence):
        pos = before = 0
        step = 1 << ((len(self.tree)-1).bit_length()-1)
        while step:
            nxt = pos + step
            if nxt < len(self.tree) and before + self.tree[nxt] <= occurrence:
                pos = nxt
                before += self.tree[nxt]
            step //= 2
        return pos, before


class MultisetIndex:
    """Immutable-by-convention index; each operation starts with fresh counts."""

    def __init__(self, bag: Iterable[str]):
        counts = Counter(symbols(bag))
        self._alphabet = tuple(sorted(counts))
        self._position = {token: i for i, token in enumerate(self._alphabet)}
        self._counts = tuple(counts[token] for token in self._alphabet)
        total = 1
        size = 0
        for count in self._counts:
            size += count
            total *= comb(size, count)
        self.size = size
        self.total = total

    def prefix(self, sequence: Iterable[str]) -> tuple[int, int]:
        """Half-open global rank interval. Reject infeasible prefixes."""
        counts = list(self._counts)
        frequencies = Counts(counts)
        remaining = self.size
        low, width = 0, self.total
        for i, token in enumerate(symbols(sequence)):
            pos = self._position.get(token)
            if pos is None or counts[pos] == 0:
                raise ValueError(f"token at offset {i} is absent or exhausted")
            low += width * frequencies.before(pos) // remaining
            width = width * counts[pos] // remaining
            frequencies.remove(pos)
            counts[pos] -= 1
            remaining -= 1
        return low, low + width

    def rank(self, sequence: Iterable[str]) -> int:
        """Return a zero-based rank for a complete arrangement."""
        sequence = symbols(sequence)
        if len(sequence) != self.size:
            raise ValueError(f"rank needs exactly {self.size} tokens")
        return self.prefix(sequence)[0]

    def unrank(self, index: int) -> tuple[str, ...]:
        if type(index) is not int or not 0 <= index < self.total:
            raise ValueError("rank is outside [0, total) or is not an integer")
        counts = list(self._counts)
        frequencies = Counts(counts)
        width = self.total
        result = []
        for remaining in range(self.size, 0, -1):
            occurrence = index * remaining // width
            pos, before = frequencies.select(occurrence)
            index -= width * before // remaining
            width = width * counts[pos] // remaining
            frequencies.remove(pos)
            counts[pos] -= 1
            result.append(self._alphabet[pos])
        return tuple(result)


    def window(self, start, stop):
        """Stream a half-open rank interval, performing integer unranking only once."""
        if type(start) is not int or type(stop) is not int or not 0 <= start <= stop <= self.total:
            raise ValueError("window must satisfy 0 <= start <= stop <= total")
        if start == stop:
            return
        row = list(self.unrank(start))
        yield tuple(row)
        for _ in range(start + 1, stop):
            pivot = len(row) - 2
            while row[pivot] >= row[pivot + 1]:
                pivot -= 1
            successor = len(row) - 1
            while row[successor] <= row[pivot]:
                successor -= 1
            row[pivot], row[successor] = row[successor], row[pivot]
            row[pivot+1:] = reversed(row[pivot+1:])
            yield tuple(row)


def decimal_text(value: int) -> str:
    # Decimal(int) is exact and supports results past Python's int↔str digit cap.
    return str(Decimal(value))


def parse_index(text: str) -> int:
    if re.fullmatch(r"[0-9]+", text) is None:
        raise ValueError("rank must contain decimal digits 0–9")
    return int(Decimal(text))


def read_sequence(text: str, token_mode: bool):
    if token_mode:
        value = json.loads(text)
        if not isinstance(value, list):
            raise ValueError("token input must be a JSON array")
        return symbols(value)
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokens", action="store_true", help="read sequences as JSON arrays of strings")
    sub = parser.add_subparsers(dest="op", required=True)
    for name, description, extra in [
        ("count", "count all distinct arrangements", None),
        ("rank", "find a complete arrangement's zero-based index", "sequence"),
        ("unrank", "retrieve the arrangement at an index", "index"),
        ("prefix", "find a prefix's half-open interval", "sequence"),
    ]:
        cmd = sub.add_parser(name, help=description, description=description)
        cmd.add_argument("bag")
        if extra:
            cmd.add_argument(extra)
    window = sub.add_parser("window", help="stream a half-open rank window as JSON lines")
    window.add_argument("bag")
    window.add_argument("start")
    window.add_argument("stop")
    args = parser.parse_args(argv)
    try:
        book = MultisetIndex(read_sequence(args.bag, args.tokens))
        if args.op == "window":
            start, stop = parse_index(args.start), parse_index(args.stop)
            for rank, seq in enumerate(book.window(start, stop), start):
                print(json.dumps({"rank": decimal_text(rank), "sequence": list(seq) if args.tokens else "".join(seq)}))
            return
        if args.op == "count":
            result = {"total": decimal_text(book.total)}
        elif args.op == "unrank":
            seq = book.unrank(parse_index(args.index))
            result = {"sequence": list(seq) if args.tokens else "".join(seq)}
        else:
            seq = read_sequence(args.sequence, args.tokens)
            if args.op == "rank":
                result = {"rank": decimal_text(book.rank(seq))}
            else:
                start, stop = book.prefix(seq)
                result = {"start": decimal_text(start), "stop": decimal_text(stop),
                          "count": decimal_text(stop - start)}
    except (ValueError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
