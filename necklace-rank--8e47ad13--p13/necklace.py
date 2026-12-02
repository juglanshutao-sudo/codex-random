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
        remaining = self.size
        low, width = 0, self.total
        for i, token in enumerate(symbols(sequence)):
            pos = self._position.get(token)
            if pos is None or counts[pos] == 0:
                raise ValueError(f"token at offset {i} is absent or exhausted")
            low += width * sum(counts[:pos]) // remaining
            width = width * counts[pos] // remaining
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
        width = self.total
        result = []
        for remaining in range(self.size, 0, -1):
            occurrence = index * remaining // width
            before = 0
            for pos, count in enumerate(counts):
                if occurrence < before + count:
                    break
                before += count
            index -= width * before // remaining
            width = width * counts[pos] // remaining
            counts[pos] -= 1
            result.append(self._alphabet[pos])
        return tuple(result)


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
    args = parser.parse_args(argv)
    try:
        book = MultisetIndex(read_sequence(args.bag, args.tokens))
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
