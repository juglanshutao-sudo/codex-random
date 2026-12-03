"""Standalone risk spike: inputs are ordered (source, exit set) pairs."""

def choose(candidates, ancestors):
    kept = []
    for source, exits in candidates:
        conflicts = [(s, e) for s, e in kept if exits & e]
        if all(s in ancestors[source] for s, _ in conflicts):
            kept = [item for item in kept if item not in conflicts]
            kept.append((source, exits))
    return [s for s, _ in kept]

if __name__ == "__main__":
    parents = {"left": {"deck"}, "right": {"deck"}, "deck": set()}
    both = {"deck", "left", "right"}
    cases = [
        ("orthogonal", [("left", {"left"}), ("right", {"right"})], ["left", "right"]),
        ("descendant", [("deck", both), ("right", {"right"})], ["right"]),
        ("early region", [("left", both), ("right", both)], ["left"]),
    ]
    for name, candidates, expected in cases:
        actual = choose(candidates, parents)
        print(name, "expected", expected, "observed", actual)
        assert actual == expected
