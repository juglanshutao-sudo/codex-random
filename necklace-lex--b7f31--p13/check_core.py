"""Direct-definition oracle for a bounded complete word space."""
from itertools import product
from words import factor_runs, least_shift, root_length


def factor_partitions(word, previous=None):
    if not word:
        yield []
        return
    for end in range(1, len(word) + 1):
        piece = word[:end]
        if previous is not None and piece > previous:
            continue
        if any(piece >= piece[i:] for i in range(1, end)):
            continue
        for tail in factor_partitions(word[end:], piece):
            yield [piece, *tail]


def check():
    for size in range(8):
        tested = 0
        for word in product("abc", repeat=size):
            shifts = [word[i:] + word[:i] for i in range(size)] or [()]
            assert least_shift(word) == shifts.index(min(shifts)), word
            periods = [p for p in range(1, size + 1) if word[:p] * (size // p) == word]
            assert root_length(word) == (min(periods) if periods else 0), word
            factors = []
            start = 0
            for width, count in factor_runs(word):
                for _ in range(count):
                    factors.append(word[start:start + width])
                    start += width
            assert list(factor_partitions(word)) == [factors], word
            tested += 1
        print(f"length={size} checked={tested} mismatches=0")


if __name__ == "__main__":
    check()
