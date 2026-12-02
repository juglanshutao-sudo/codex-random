"""Enumerate every analysis of a toy spelling before implementing the decoder."""
from itertools import combinations
from fractions import Fraction

counts = {"an": 3, "other": 2, "another": 1}
for copies in (0, 5):
    freq = dict(counts, an=3+copies, other=2+copies)
    denom = 1 + sum(freq.values())
    walks = []
    text = "another"
    for n in range(len(text)):
        for cuts in combinations(range(1, len(text)), n):
            edges = [text[a:b] for a, b in zip((0,)+cuts, cuts+(len(text),))]
            if all(t in freq or len(t) == 1 for t in edges):
                score = Fraction(1)
                for t in edges:
                    score *= Fraction(freq.get(t, 1), denom)
                walks.append((score, edges))
    top = sorted(walks, reverse=True)[:2]
    print("copies", copies, "top", [(str(p), " ".join(s)) for p, s in top])
    assert top[0][1] == (["another"] if copies == 0 else ["an", "other"])
