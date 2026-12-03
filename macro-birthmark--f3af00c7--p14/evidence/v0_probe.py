"""Run before the parser: two binding problems reduced to scope sets."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Binding:
    name: str
    scopes: frozenset
    value: int

def resolve(name, scopes, candidates):
    eligible = [b for b in candidates if b.name == name and b.scopes <= scopes]
    winners = [b for b in eligible if all(c.scopes <= b.scopes for c in eligible)]
    if len(winners) != 1:
        raise ValueError("missing or ambiguous")
    return winners[0]

if __name__ == "__main__":
    F = frozenset
    outer = Binding("t", F({1}), 10)
    inner = Binding("t", F({1, 2, 3}), 1)
    found = resolve("t", F({1, 3}), [outer, inner])
    assert found == outer
    print("Introduced binder {1,2,3}; passed t {1,3} =>", found.value)
    definition = Binding("k", F({1}), 5)
    caller = Binding("k", F({1, 2}), 50)
    found = resolve("k", F({1, 3}), [definition, caller])
    assert found == definition
    print("Definition-site k {1,3}; caller binder {1,2} =>", found.value)
