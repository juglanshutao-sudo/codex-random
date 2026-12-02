"""Compare paragraph layouts before and after a single word replacement."""
import argparse
from pathlib import Path


def check(lengths, width):
    if width < 1 or not lengths or any(x < 1 or x > width for x in lengths):
        raise ValueError("width must fit every word, and the paragraph must contain words")


def optimize(lengths, width, original=(), penalty=0, *, quality_first=False):
    """Shortest path (ends excluded from output). Leftmost predecessor breaks ties."""
    check(lengths, width)
    if penalty < 0:
        raise ValueError("penalty must be nonnegative")
    old = set(original)
    n = len(lengths)
    # At most n-1 break positions differ. An integer weight n therefore makes
    # quality strictly primary, with churn deciding only equal quality.
    if quality_first and penalty:
        raise ValueError("quality_first and a regularization penalty are mutually exclusive")
    quality_scale = n if quality_first else 1
    if quality_first:
        penalty = 1
    cost = [0] + [float("inf")] * n
    previous = [0] * (n + 1)
    for end in range(1, n + 1):
        used = -1
        # |B ^ O| = |O| + sum(+1 for new breaks, -1 for retained breaks).
        adjustment = 0 if end == n else penalty * (-1 if end in old else 1)
        for start in range(end - 1, -1, -1):
            used += lengths[start] + 1
            if used > width:
                break
            candidate = cost[start] + adjustment
            if end != n:
                candidate += quality_scale * (width - used) ** 2
            if candidate <= cost[end]:
                cost[end] = candidate
                previous[end] = start
    cuts = []
    i = previous[n]
    while i:
        cuts.append(i)
        i = previous[i]
    return tuple(reversed(cuts))


def first_fit(lengths, width):
    check(lengths, width)
    used = -1
    cuts = []
    for i, length in enumerate(lengths):
        if used + 1 + length > width:
            cuts.append(i)
            used = -1
        used += length + 1
    return tuple(cuts)


def measure(lengths, width, cuts, old):
    bounds = (0, *cuts, len(lengths))
    cost = sum((width - sum(lengths[a:b]) - (b - a - 1)) ** 2
               for a, b in zip(bounds[:-2], bounds[1:-1]))
    return cost, len(set(cuts) ^ set(old))


def read_words(path):
    text = path.read_text(encoding="utf-8")
    if any(not c.isascii() or (not c.isprintable() and c not in " \n\r\t") for c in text):
        raise ValueError("expected one paragraph of printable ASCII words")
    if any(not line.strip() for line in text.strip().splitlines()):
        raise ValueError("only one paragraph is supported")
    return text.split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--width", type=int, default=40)
    parser.add_argument("--penalty", type=int, default=16)
    args = parser.parse_args()
    try:
        old, new = read_words(args.before), read_words(args.after)
        if len(old) != len(new) or sum(x != y for x, y in zip(old, new)) != 1:
            raise ValueError("supply equal-length word lists with exactly one word replaced")
        lengths = list(map(len, new))
        original = optimize(list(map(len, old)), args.width)
        layouts = [("original", old, original), ("first-fit", new, first_fit(lengths, args.width)),
                   ("free", new, optimize(lengths, args.width)),
                   ("quality-first", new, optimize(lengths, args.width, original, quality_first=True)),
                   ("stable", new, optimize(lengths, args.width, original, args.penalty))]
        for name, words, ends in layouts:
            cost, edits = measure(list(map(len, words)), args.width, ends, original)
            print(f"[{name}] raggedness={cost} break_changes={edits} internal_breaks={list(ends)}")
            begin = 0
            for end in (*ends, len(words)):
                print(" ".join(words[begin:end]))
                begin = end
            print()
    except (OSError, ValueError) as exc:
        parser.exit(2, f"breakwater: {exc}\n")


if __name__ == "__main__":
    main()
