"""Forward, independent checks of the backward policy evaluation."""
from collections import defaultdict, deque
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path
import json

from core import Analysis, Book, BOOKS, POLICIES, load_book


def forward_mean(a):
    mass = {0: Fraction(1)}
    mean = Fraction(0)
    while mass:
        upcoming = defaultdict(Fraction)
        for s, p in mass.items():
            choices = [t for m, t in enumerate(a.choice[s]) if m != a.book.decode[s]]
            for t in choices:
                if t is not None:
                    assert t > s and t & s == s
                    upcoming[t] += p / len(choices)
        mean += sum(upcoming.values())
        mass = upcoming
    return mean


def bfs_failure(a):
    queue = deque([(0, 0)])
    visited = {0}
    while queue:
        s, depth = queue.popleft()
        for t in a.choice[s]:
            if t is None:
                return depth + 1
            if t not in visited:
                visited.add(t)
                queue.append((t, depth + 1))
    raise AssertionError("no failure")


def reference_horizons(book):
    # Iterate viable sets from horizon zero using full scans, including same states.
    states = range(len(book.decode))
    viable = set(states)
    depth = 0
    while True:
        next_set = {s for s in states
                    if len({book.decode[t] for t in viable
                            if (t & s) == s and book.decode[t] is not None}) == book.symbols}
        if 0 not in next_set:
            return depth
        viable = next_set
        depth += 1


def check():
    out = {}
    for book in BOOKS.values():
        g = reference_horizons(book)
        for p in POLICIES:
            a = Analysis(book, p)
            assert forward_mean(a) == a.mean[0]
            assert bfs_failure(a) == len(a.witness()) == a.guarantee[0] + 1
            assert not a.trace(a.witness())[-1]["accepted"]
            if p == "maximin":
                assert a.guarantee[0] == g
            for s, row in enumerate(a.choice):
                for m, t in enumerate(row):
                    if t is not None:
                        assert book.decode[t] == m and t & s == s
                    else:
                        assert not any(v == m and k & s == s for k, v in enumerate(book.decode))
        out[book.name] = {"maximin_reference_rounds": g, "states": len(book.decode)}
    for name, h in (("rs3", 2), ("klarner5", 3)):
        a = Analysis(BOOKS[name], "maximin")
        for messages in product(range(a.book.symbols), repeat=h):
            assert [step["read"] for step in a.trace(messages)] == list(messages)
        out[name]["complete_histories_checked"] = a.book.symbols**h
    assert load_book(str(Path(__file__).parent / "examples/rs3.json")) == BOOKS["rs3"]
    a = Analysis(BOOKS["rs3"], "minflip")
    assert [r["flips"] for r in a.trace([0, 1, 1])] == [0, 1, 0]
    all_two = [reference_horizons(Book("perm", 2, 4, d)) for d in permutations(range(4))]
    assert all_two == [1] * 24
    out["two_cells_four_symbols"] = {"surjective_tables": 24, "best_guarantee": max(all_two)}
    return out


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
