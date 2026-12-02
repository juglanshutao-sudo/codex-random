"""Minimal counterexample for merging a partial suffix of history."""
import json

chronological = [[["alpha", 1, "old"]], [["alpha", 2, None]], [["beta", 3, "new"]]]
recent = {k: (seq, val) for table in chronological[1:] for k, seq, val in table}
out = {}
for discard in (True, False):
    visible = {k: v for k, _, v in chronological[0]}
    for k, (_, v) in recent.items():
        if v is None:
            if not discard:
                visible.pop(k, None)
        else:
            visible[k] = v
    out["drop_partial" if discard else "retain_partial"] = visible
assert "alpha" in out["drop_partial"] and "alpha" not in out["retain_partial"]
print(json.dumps(out, indent=2))
