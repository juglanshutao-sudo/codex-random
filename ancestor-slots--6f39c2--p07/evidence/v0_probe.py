"""Bounded experiment: count arrivals while detecting returns on the current chain."""
from collections import Counter
import json


CASES = {
    "diamond": {"R": ["A", "B"], "A": ["C"], "B": ["C"]},
    "unequal": {"R": ["A", "C"], "A": ["C"]},
    "cycle": {"R": ["A"], "A": ["B"], "B": ["A"]},
}


def inspect(graph, depth, global_seen=False):
    rows, loops = [], []
    seen = {"R"}
    front = [("R",)]
    for _ in range(depth):
        next_front = []
        for chain in front:
            for dest in graph.get(chain[-1], []):
                if dest in chain:
                    loops.append(chain + (dest,))
                elif not global_seen or dest not in seen:
                    seen.add(dest)
                    next_front.append(chain + (dest,))
        front = next_front
        rows.append(dict(Counter(chain[-1] for chain in front)))
    return {"rows": rows, "loops": loops}


if __name__ == "__main__":
    data = {name: {mode: inspect(graph, 3, mode == "global") for mode in ("global", "chain")}
            for name, graph in CASES.items()}
    assert data["diamond"]["global"]["rows"][1] == {"C": 1}
    assert data["diamond"]["chain"]["rows"][1] == {"C": 2}
    assert data["unequal"]["chain"]["rows"] == [{"A": 1, "C": 1}, {"C": 1}, {}]
    assert data["cycle"]["chain"]["loops"] == [("R", "A", "B", "A")]
    print(json.dumps(data, ensure_ascii=False, indent=2))
