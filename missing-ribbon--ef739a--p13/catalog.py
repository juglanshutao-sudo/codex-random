"""Count shortest absent subsequences and select one by its one-based alphabetic rank."""
import argparse
import json
from pathlib import Path

from ordered import ShortestSuffixes, certificate
from ribbon import read, tokens


def integer_text(value):
    """Round-trip arbitrary counts despite Python's decimal conversion size limit."""
    return str(value) if value.bit_length() <= 2000 else hex(value)


class Catalog(ShortestSuffixes):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        # At the empty suffix every single symbol is absent.
        self.count = [len(self.alphabet)] * len(self.length)
        # Each entry tracks the shortest distance and number after that first token.
        branches = dict.fromkeys(self.alphabet, (0, 1))
        for i in range(len(self.stream) - 1, -1, -1):
            branches[self.stream[i]] = (self.length[i + 1], self.count[i + 1])
            target = self.length[i] - 1
            self.count[i] = sum(width for distance, width in branches.values()
                                if distance == target)

    def blocks(self, start):
        for token, hit in self.choices(start):
            yield token, hit, 1 if hit is None else self.count[hit + 1]

    def select(self, rank):
        if type(rank) is not int or not 1 <= rank <= self.count[0]:
            raise ValueError("rank must lie in 1.." + integer_text(self.count[0]))
        start = 0
        word, trace = [], []
        while True:
            for token, hit, width in self.blocks(start):
                if rank <= width:
                    break
                rank -= width
            word.append(token)
            trace.append(hit)
            if hit is None:
                return certificate(self.data, word, trace)
            start = hit + 1

    def locate(self, word):
        word = tokens(word)
        if len(word) != self.length[0]:
            raise ValueError("word length differs from shortest absent length")
        start, rank = 0, 1
        for target in word:
            for token, hit, width in self.blocks(start):
                if token == target:
                    break
                rank += width
            else:
                raise ValueError("word is not a shortest absent subsequence")
            if hit is None:
                return rank
            start = hit + 1
        raise ValueError("word embeds completely")


def parse_rank(text):
    return int(text, 16 if text.lower().startswith("0x") else 10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rank", default=1, type=parse_rank, help="one-based, decimal or 0x hex")
    mode.add_argument("--locate", type=Path, help="UTF-8 JSON string or array of tokens")
    parser.add_argument("--certificate", type=Path, help="write standalone V1 membership certificate")
    args = parser.parse_args()
    try:
        catalog = Catalog(read(args.input))
        rank = catalog.locate(read(args.locate)) if args.locate is not None else args.rank
        cert = catalog.select(rank)
        summary = {"shortest_length": catalog.length[0], "count": integer_text(catalog.count[0]),
                   "rank": integer_text(rank), "witness": cert["absent"]}
        if args.certificate is not None:
            args.certificate.write_text(json.dumps(cert, ensure_ascii=False, indent=2)+"\n",
                                        encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
