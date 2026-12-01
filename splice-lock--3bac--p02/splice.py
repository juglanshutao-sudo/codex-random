"""Inspect matched single-bit deletions in relabelings of a binary prefix tree."""
import argparse
import json
from fractions import Fraction
from itertools import accumulate
from pathlib import Path

from law import law_report


class Code:
    def __init__(self, words):
        if not isinstance(words, dict) or len(words) < 2:
            raise ValueError("a book requires at least two symbols")
        clades = {}
        for symbol, word in words.items():
            if not isinstance(symbol, str) or not symbol:
                raise ValueError("symbols must be nonempty strings")
            if not isinstance(word, str) or not word or set(word) - set("01"):
                raise ValueError("codewords must be nonempty binary strings")
            for end in range(len(word)):
                clades.setdefault(word[:end], set()).add(symbol)
        self.words = dict(words)
        self.leaves = {word: letter for letter, word in words.items()}
        if len(self.leaves) != len(words) or self.leaves.keys() & clades.keys():
            raise ValueError("duplicate or prefix-overlapping codeword")
        nodes = self.leaves.keys() | clades.keys()
        if any(node + bit not in nodes for node in clades for bit in "01"):
            raise ValueError("book must be a complete binary prefix tree")
        self.clades = {frozenset(group) for group in clades.values()}

    def scan(self, bits):
        ends = [0]
        letters = []
        state = ""
        for end, bit in enumerate(bits, start=1):
            state += bit
            if state in self.leaves:
                letters.append(self.leaves[state])
                ends.append(end)
                state = ""
        return letters, ends, state


def channel(data):
    if not isinstance(data, dict):
        raise ValueError("channel must be an object with weights and books")
    weights = data.get("weights")
    mappings = data.get("books")
    if not isinstance(weights, dict) or not weights or any(
        type(w) is not int or w <= 0 for w in weights.values()
    ):
        raise ValueError("weights must be positive integer symbol counts")
    if not isinstance(mappings, dict) or not mappings:
        raise ValueError("at least one named book is required")
    books = {name: Code(mapping) for name, mapping in mappings.items()}
    shape = next(iter(books.values())).clades
    for book in books.values():
        if book.words.keys() != weights.keys() or book.clades != shape:
            raise ValueError("all books must relabel the same tree on the same symbols")
    return weights, books


def trace(book, message, drop, horizon):
    if not isinstance(message, list) or not message or any(
        not isinstance(s, str) or s not in book.words for s in message
    ):
        raise ValueError("message must be a nonempty array of known symbols")
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    words = [book.words[s] for s in message]
    clean = "".join(words)
    if type(drop) is not int or not 0 <= drop < len(clean):
        raise ValueError("drop must be a zero-based bit index within the stream")
    damaged = clean[:drop] + clean[drop + 1:]
    original = list(accumulate(map(len, words), initial=0))
    decoded, damaged_ends, suffix = book.scan(damaged)
    available = len(damaged) - drop
    observed = min(horizon, available)
    ends = set(damaged_ends)
    hit = next((b for b in original if drop < b <= drop + observed + 1 and b - 1 in ends), None)
    lag = None if hit is None else hit - 1 - drop
    return {
        "clean_bits": clean, "damaged_bits": damaged, "deleted_bit": clean[drop],
        "true_boundaries": original, "damaged_boundaries": damaged_ends,
        "decoded": decoded, "unfinished_suffix": suffix, "drop": drop,
        "horizon": horizon, "available_followup": observed, "delay": lag,
        "true_hit": hit, "damaged_hit": None if hit is None else hit - 1,
        "censor": None if hit is not None else ("eof" if available < horizon else "horizon"),
    }


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    ops = parser.add_subparsers(dest="command", required=True)
    p = ops.add_parser("trace", help="compare boundaries after one chosen deletion")
    p.add_argument("channel")
    p.add_argument("case", help="JSON object containing message, drop and horizon")
    p = ops.add_parser("law", help="compute the exact finite-horizon tail under iid typical-bit sampling")
    p.add_argument("channel")
    p.add_argument("--horizon", type=int, default=12)
    args = parser.parse_args()
    try:
        weights, books = channel(read(args.channel))
        if args.command == "law":
            result = law_report(weights, books, args.horizon)
        else:
            case = read(args.case)
            if not isinstance(case, dict) or not {"message","drop","horizon"} <= case.keys():
                raise ValueError("case must contain message, drop and horizon")
            book = next(iter(books.values()))
            rate = Fraction(sum(w * len(book.words[s]) for s, w in weights.items()), sum(weights.values()))
            result = {"bits_per_symbol": str(rate), "books": {
                name: trace(b, case["message"], case["drop"], case["horizon"])
                for name, b in books.items()
            }}
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as err:
        parser.exit(2, f"splice: {err}\n")


if __name__ == "__main__":
    main()
