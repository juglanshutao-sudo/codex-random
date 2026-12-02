"""Run against a review snapshot of Missing Ribbon with PYTHONPATH set to it."""
import random

from ribbon import analyze, verify


def oracle(stream, alphabet):
    # Minimum absent length for each suffix. For a requested leading token,
    # use its earliest available match, keeping the longest possible suffix.
    n = len(stream)
    dist = [1] * (n + 1)
    first = {}
    for start in reversed(range(n)):
        first[stream[start]] = start
        dist[start] = min(1 + dist[first[t] + 1] if t in first else 1 for t in alphabet)
    return dist[0]


rng = random.Random(714)
for n in (0, 1, 8, 37, 100):
    for size in (1, 2, 4, 8):
        alphabet = ["ab", "a", "b", "abc", "é", "e\u0301", "📯", " "][:size]
        for _ in range(25):
            stream = rng.choices(alphabet, k=n)
            data = dict(alphabet=alphabet, stream=stream)
            cert = analyze(data)
            assert cert["index"] + 1 == oracle(stream, alphabet)
            verify(data, cert)
            rest = iter(stream)
            assert not all(any(x == t for x in rest) for t in cert["absent"])
print("500 suffix-DP comparisons and independent membership checks passed")

data = dict(alphabet=["ab", "a", "b"], stream=["a","b","ab"])
cert = analyze(data)
cert.update(absent=["a", "a"], greedy_positions=[0, None])
verify(data, cert)
cert.update(absent=["a", "b"])
try:
    verify(data, cert)
except ValueError:
    print("accepted alternate shortest witness aa, rejected present witness a,b")
else:
    raise AssertionError("verifier accepted a present subsequence")
