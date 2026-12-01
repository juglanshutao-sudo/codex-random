"""Direct finite word reduction, independent of the alignment enumerator."""
from functools import cache


def oracle(rules):
    @cache
    def forms(word):
        leaves = set()
        branches = set()
        for start in range(len(word)):
            for lhs, rhs in rules:
                if word.startswith(lhs, start):
                    branches.add(word[:start] + rhs + word[start + len(lhs):])
        for child in branches:
            leaves.update(forms(child))
        return frozenset(leaves if branches else {word})
    return forms


if __name__ == "__main__":
    for name, rules, word, expected in [
        ("diamond", [("ab", "p"), ("bc", "q"), ("pc", "x"), ("aq", "x")], "abc", {"x"}),
        ("interior deletion", [("abc", "u"), ("b", "")], "abc", {"ac", "u"}),
        ("self overlap", [("ff", "g")], "fff", {"fg", "gf"}),
    ]:
        got = oracle(rules)(word)
        if got != expected:
            raise ValueError((name, got))
        print(f"{name} | {word} => {', '.join(sorted(got))}")
