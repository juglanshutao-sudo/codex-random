"""Finite risk probe. Use from the project root. No symbolic acceleration."""
from collections import deque
import json
from pathlib import Path


def explore(net, depth=12):
    start = tuple(net["initial"])
    paths = {start: ()}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        if len(paths[state]) == depth:
            continue
        for t in net["transitions"]:
            if any(x < w for x, w in zip(state, t["pre"])):
                continue
            dest = tuple(x - w + v for x, w, v in zip(state, t["pre"], t["post"]))
            if dest not in paths:
                paths[dest] = paths[state] + (t["name"],)
                queue.append(dest)
    return paths


for name in ("exclusive", "pipeline"):
    net = json.loads(Path(f"examples/{name}.json").read_text())
    reached = explore(net)
    print(f"{name}: {len(reached)} concrete states through depth 12")
    for target in net["targets"]:
        state = next((s for s in reached if all(x >= y for x, y in zip(s, target))), None)
        print(target, "unseen" if state is None else f"{state} via {list(reached[state])}")
    if name == "exclusive":
        assert all(sum(s[:3]) == 1 and s[3] * s[4] == 0 for s in reached)
        assert max(s[3] for s in reached) > 1 and max(s[4] for s in reached) > 1
    else:
        assert (4, 2) in reached and len(reached[(4, 2)]) == 7
