"""Run with the frozen project directory as the sole argument."""
import itertools
from collections import Counter
from fractions import Fraction
from functools import cache
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from core import Analysis, Book, BOOKS


def check(book):
    buckets = [[i for i, symbol in enumerate(book.decode) if symbol == m]
               for m in range(book.symbols)]
    for policy in ["minflip", "maximin", "expect"]:
        actual = Analysis(book, policy)
        @cache
        def solve(s):
            terms = []
            for m, bucket in enumerate(buckets):
                if m == book.decode[s]:
                    assert actual.choice[s][m] == s
                    continue
                children = [t for t in bucket if s & t == s]
                if not children:
                    assert actual.choice[s][m] is None
                    terms.append((0, Fraction()))
                    continue
                def key(t):
                    g, e = solve(t)
                    primary = {"minflip": 0, "maximin": g, "expect": e}[policy]
                    return -primary, (s ^ t).bit_count(), t
                t = min(children, key=key)
                assert t == actual.choice[s][m]
                g, e = solve(t)
                terms.append((1+g, 1+e))
            return min(g for g, e in terms), sum(e for g, e in terms)/len(terms)

        for s in range(len(book.decode)):
            g, e = solve(s)
            assert (g, e) == (actual.guarantee[s], actual.mean[s])
        if book.name in BOOKS:
            print(book.name, policy, *solve(0))
    return len(book.decode)*3


records = Counter()
for q in (2, 3, 4):
    for decoded in itertools.product([None, *range(q)], repeat=4):
        if not set(range(q)).issubset(decoded):
            continue
        check(Book("tiny", 2, q, decoded))
        records[q] += 1
print("all surjective 2-cell tables, including null states:", sorted(records.items()))
print("preset state-policy triples:", sum(check(book) for book in BOOKS.values()))
