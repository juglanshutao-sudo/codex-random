"""Independent pocket check. Left stack advances; right stack retreats."""
import json

front_back_expected = [[8, 1, 2, 7], [6, 3, 4, 5]]
leaves = list(range(1, 9))
observed = []
while leaves:
    outer = [leaves.pop(), leaves.pop(0)]
    inner = [leaves.pop(0), leaves.pop()]
    observed.append(outer + inner)
requested = {1, 7, 8}
selected = [i + 1 for i, sheet in enumerate(observed) if requested.intersection(sheet)]
assert observed == front_back_expected and selected == [1]
print(json.dumps(dict(requested=sorted(requested), sheets=observed, selected=selected,
                      emitted_faces=2 * len(selected)), indent=2))
