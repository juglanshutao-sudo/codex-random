"""Find the first shortest absent subsequence in the caller's alphabet order."""
import argparse
from bisect import bisect_left
import json
from pathlib import Path

from ribbon import analyze, instance, read, verify


class ShortestSuffixes:
    """Distances to the first failed symbol and sparse occurrence lists."""

    def __init__(self, data):
        self.alphabet, stream = instance(data)
        self.positions = {token: [] for token in self.alphabet}
        for i, token in enumerate(stream):
            self.positions[token].append(i)
        self.stream = stream
        self.length = [1] * (len(stream) + 1)
        after_first = dict.fromkeys(self.alphabet, 0)
        for i in range(len(stream) - 1, -1, -1):
            after_first[stream[i]] = self.length[i + 1]
            self.length[i] = 1 + min(after_first.values())

    def choices(self, start):
        """Yield just the branches that attain the shortest length, in alphabet order."""
        for token in self.alphabet:
            occurrences = self.positions[token]
            j = bisect_left(occurrences, start)
            hit = occurrences[j] if j < len(occurrences) else None
            remaining = self.length[hit + 1] if hit is not None else 0
            if remaining + 1 == self.length[start]:
                yield token, hit


def certificate(data, word, trace):
    result = analyze(data)
    result.update(absent=word, greedy_positions=trace)
    verify(data, result)
    return result


def first(data):
    suffixes = ShortestSuffixes(data)
    start = 0
    word, trace = [], []
    while True:
        token, hit = next(suffixes.choices(start))
        word.append(token)
        trace.append(hit)
        if hit is None:
            return certificate(data, word, trace)
        start = hit + 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(first(read(args.input)), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
