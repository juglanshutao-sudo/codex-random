"""Risk probe for NULL, an unrestricted maximum, bounds and negative defaults."""
import itertools
import json
from collections import Counter

choices = ("H", "He", "C", "O", "N", "Cl")
key = {"H": 1, "O": 1, "Cl": -1}
observed = {}
for flags in itertools.product((False, True), repeat=len(choices)):
    answer = tuple(i for i, keep in zip(choices, flags) if keep)
    raw = sum(key.get(i, -2) for i in answer)
    observed[answer] = 0 if not answer else min(2, max(0, raw))

assert len(observed) == 64
assert observed["H", "O"] == 2
assert observed["H", "O", "Cl"] == 1
assert observed["H", "He", "O"] == 0
assert list(observed.values()).count(2) == 1
# Positive lowerBound cannot override the separate NULL branch in the template.
assert (0 if not () else max(1, 0)) == 0
print(json.dumps({"probe": "official-water-parameter-projection", "responses": len(observed),
                  "scores": dict(sorted(Counter(observed.values()).items())),
                  "witnesses": {"H+O": observed["H", "O"], "H+O+Cl": observed["H", "O", "Cl"],
                                "H+He+O": observed["H", "He", "O"], "NULL": observed[()]}},
                 indent=2))
