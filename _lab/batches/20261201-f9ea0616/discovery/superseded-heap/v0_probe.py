"""Finite feasibility probe in a 15-cell arena. No project imports."""
import json
from itertools import groupby


def probe(sizes, policy):
    cells = [0] * 8 + [1] + [0] * 6
    rows = []
    for index, size in enumerate(sizes, 2):
        holes = []
        for value, group in groupby(enumerate(cells), key=lambda cell: cell[1]):
            addresses = [address for address, _ in group]
            if value == 0 and len(addresses) >= size:
                holes.append((addresses[0], len(addresses)))
        if holes:
            start, _ = holes[0] if policy == "first" else min(holes, key=lambda h: (h[1], h[0]))
            cells[start:start + size] = [index] * size
        else:
            start = None
        rows.append({"request": size, "start": start, "free_after": cells.count(0)})
    return rows


if __name__ == "__main__":
    trials = {}
    for label, sizes, successes in [
        ("preserve_large_hole", [5, 8], (1, 2)),
        ("pack_large_hole", [4, 4, 6], (3, 2)),
    ]:
        trials[label] = {policy: probe(sizes, policy) for policy in ("first", "best")}
        observed = tuple(sum(row["start"] is not None for row in rows)
                         for rows in trials[label].values())
        assert observed == successes, (observed, successes)
    print(json.dumps(trials, indent=2))
