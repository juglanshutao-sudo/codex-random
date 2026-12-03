"""Independently glue long band sides to the gaps on a vertex disc."""
import json
from pathlib import Path

base = Path(__file__).resolve().parents[1]
for file, expected in [("interlaced", 1), ("unlinked", 3)]:
    data = json.loads((base / "examples" / (file + ".json")).read_text())
    order = data["vertices"]["hub"]
    # Each gap is initially one boundary segment, named by its right endpoint.
    pieces = [{d} for d in order]
    for a, b in data["edges"].values():
        for left, right in [(a, b), (b, a)]:
            right_gap = order[(order.index(right) + 1) % len(order)]
            touching = [part for part in pieces if left in part or right_gap in part]
            pieces = [part for part in pieces if part not in touching] + [set.union(*touching)]
    assert len(pieces) == expected
    print(file, sorted(sorted(part) for part in pieces), "boundaries", len(pieces),
          "capped genus", (2 - (1 - 2 + len(pieces))) // 2)
