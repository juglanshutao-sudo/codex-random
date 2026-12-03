"""Is a conditionally observed delay still advancing on the base clock?"""
import json

inputs = [(False, 8), (False, 13), (True, 21), (False, 34), (True, 55)]
gated, clocked = None, None
rows = []
for t, (show, position) in enumerate(inputs):
    rows.append({"tick": t, "show": show, "input": position,
                 "gated": gated if show else -1,
                 "clocked": clocked if show else -1})
    if show:
        gated = position
    clocked = position
assert [row["clocked"] for row in rows] == [-1, -1, 13, -1, 34]
assert [row["gated"] for row in rows] == [-1, -1, None, -1, 21]
print(json.dumps(rows, indent=2))
