"""Independent small-n oracle: build all words, physically delete each position."""
from itertools import product


def all_words(n):
    return map("".join, product("01", repeat=n))


def descendants(n):
    result = {}
    for word in all_words(n):
        residue = sum(i * int(b) for i, b in enumerate(word, 1)) % (n + 1)
        for offset in range(n):
            shorter = word[:offset] + word[offset + 1:]
            parents = result.setdefault((residue, shorter), {})
            parents.setdefault(word, []).append(offset + 1)
    return result


if __name__ == "__main__":
    for n in range(1, 12):
        table = descendants(n)
        assert len(table) == (n+1) * 2**(n-1)
        assert all(len(parents) == 1 for parents in table.values())
        print(n, len(table), max(len(p) for x in table.values() for p in x.values()))
