"""Bounded independent V0 experiment. Run from the project directory."""
from itertools import combinations, product
import json

VOCAB = ("a", "b", "ab", "ba", "aa", "bb")


def anchors(word, letter, i):
    return [(i, j) for j, char in enumerate(word) if char == letter]


def legal(words, path, rule):
    # Independent oracle reads the text between marks in the emitted poem.
    for (i, j), (k, m) in zip(path, path[1:]):
        between = words[i][j + 1:] + words[k][:m]
        if words[k][m] in between or (rule == 100 and words[i][j] in between):
            return False
    return True


def oracle(words, name, rule):
    for idx in combinations(range(len(words)), len(name)):
        choices = [anchors(words[i], letter, i) for i, letter in zip(idx, name)]
        if any(legal(words, path, rule) for path in product(*choices)):
            return True
    return False


def solve(words, name, rule, greedy=False):
    paths = [()]
    for letter in name:
        new = []
        for wordno, word in enumerate(words):
            for pos in anchors(word, letter, wordno):
                for path in paths:
                    if not path or (wordno > path[-1][0] and legal(words, [path[-1], pos], rule)):
                        new.append(path + (pos,))
                        break
        paths = new[:1] if greedy else new
    return bool(paths)


if __name__ == "__main__":
    rows = {}
    for rule in (50, 100):
        runs = misses = bad = 0
        first = None
        for words in product(VOCAB, repeat=3):
            for length in (2, 3):
                for name in map("".join, product("ab", repeat=length)):
                    runs += 1
                    truth = oracle(words, name, rule)
                    bad += solve(words, name, rule) != truth
                    if truth and not solve(words, name, rule, True):
                        misses += 1
                        first = first or dict(words=words, name=name)
        rows[rule] = dict(cases=runs, dp_errors=bad, greedy_misses=misses, first=first)
        assert bad == 0 and misses > 0
    print(json.dumps(rows, indent=2))
