"""Feasibility probe for stable membership changes and ring boundary semantics."""
from bisect import bisect_left
from hashlib import blake2b

def h(text):
    return int.from_bytes(blake2b(text.encode(), digest_size=8).digest(), "big")

def owner(key, nodes):
    ring = sorted((h("token/" + n), n) for n in nodes)
    return ring[bisect_left(ring, (h("key/" + key), "")) % len(ring)][1]

if __name__ == "__main__":
    keys = list(map(str, range(64)))
    old = [owner(k, ["a", "b", "c"]) for k in keys]
    new = [owner(k, ["a", "b", "c", "d"]) for k in keys]
    changed = [(a, b) for a, b in zip(old, new) if a != b]
    print("keys", len(keys), "moved", len(changed), "old-to-old", sum(b != "d" for _, b in changed))

    # Tiny cyclic space makes every boundary, wrap and collision observable.
    tokens = [(2, "a"), (125, "b"), (240, "c"), (125, "d")]
    errors = 0
    for point in range(256):
        points = sorted(tokens)
        actual = points[bisect_left(points, (point, "")) % len(points)][1]
        expected = min(tokens, key=lambda t: ((t[0] - point) % 256, t[1]))[1]
        errors += actual != expected
    print("exhaustive ring points", 256, "oracle mismatches", errors)
    assert changed and all(b == "d" for _, b in changed) and errors == 0
