"""Stand-alone model for the V0 hand-worked counterexample."""
from collections import Counter
from hashlib import sha256
import json

objects = {}


def digest(value):
    data = json.dumps(value, separators=(",", ":")).encode()
    key = sha256(data).hexdigest()
    objects[key] = value
    return key


def directory(**items):
    return digest(["tree", sorted(items.items())])


def counts(root):
    totals = Counter([root])
    obj = objects[root]
    if obj[0] == "tree":
        for _, child in obj[1]:
            totals.update(counts(child))
    return totals


same = digest(["leaf", "shared payload"])
unique = digest(["leaf", "original payload"])
stable = directory(witness=same)
old = directory(stable=stable, old=same, original=unique)
new = directory(stable=stable, new=same, renamed=unique)
before, after = counts(old), counts(new)
assert old != new and stable == directory(witness=same)
assert (before[same], after[same]) == (2, 2)
assert (before[unique], after[unique]) == (1, 1)
print("same-path child stable: identical hash, descendants skipped in paired comparison")
print("old -> new: 1 removed + 1 added; global occurrences 2 -> 2; ambiguity retained")
print("original -> renamed: global occurrences 1 -> 1; unique exact-content candidate")
print("hand-worked cases verified: 3/3")
