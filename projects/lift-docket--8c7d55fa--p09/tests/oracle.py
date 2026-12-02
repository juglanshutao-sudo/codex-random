"""Breadth-first search for earliest all-punctual completion, independent of the browser engine."""
import json
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def solve(shift):
    people = shift["people"]
    # Positive entries record boarding time. Zero means uncollected, -1 delivered.
    start = (0, shift["start"], (0,) * len(people))
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        (minute, floor, manifest), path = queue.popleft()
        if all(entry == -1 for entry in manifest):
            return {"title": shift["title"], "earliest": minute, "path": path,
                    "score": len(people) * 100, "discovered_states": len(seen)}
        if minute == shift["limit"]:
            continue
        next_minute = minute + 1
        # Actions which cannot lead to an all-punctual finish are pruned.
        if any(entry == 0 and person["close"] < next_minute
               for person, entry in zip(people, manifest)):
            continue
        options = [("wait", floor, manifest)]
        for delta, label in [(1, "up"), (-1, "down")]:
            if 1 <= floor + delta <= 4:
                options.append((label, floor + delta, manifest))
        if sum(entry > 0 for entry in manifest) < 2:
            for i, (person, entry) in enumerate(zip(people, manifest)):
                if entry == 0 and person["from"] == floor and person["release"] <= minute:
                    boarding = list(manifest)
                    boarding[i] = next_minute
                    options.append(("board-" + person["id"], floor, tuple(boarding)))
        for action, destination, riders in options:
            if any(entry > 0 and next_minute - entry > person["ride"]
                   for entry, person in zip(riders, people)):
                continue
            updated = tuple(-1 if entry > 0 and person["to"] == destination else entry
                            for entry, person in zip(riders, people))
            state = (next_minute, destination, updated)
            if state not in seen:
                seen.add(state)
                queue.append((state, path + [action]))
    raise ValueError("No fully punctual solution for " + shift["title"])


if __name__ == "__main__":
    shifts = json.loads((ROOT / "shifts.json").read_text())
    print(json.dumps([solve(shift) for shift in shifts], ensure_ascii=False, indent=2))
