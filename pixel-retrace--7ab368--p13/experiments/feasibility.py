"""V0 spike. A repeated one-row tile with an optional replacement or per-call copy."""
from itertools import product
import json

def execute(tile, replacement):
    return "".join(replacement.get(i, tile) for i in range(3))

original = "aa"
target = 2
rows = []
for group, scope in product(("global", "private"), (0, 1)):
    changed = original[:scope] + "b" + original[scope+1:]
    image = execute(changed, {}) if group == "global" else execute(original, {1: changed})
    if image[target] == "b":
        rows.append({"edit": group, "image": image,
                     "changed": [i for i,c in enumerate(image) if c != "a"],
                     "preserves_pin_4": image[4] == "a"})
assert len(rows) == 2 and sum(r["preserves_pin_4"] for r in rows) == 1
print(json.dumps(rows, indent=2))
