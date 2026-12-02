"""Reproduce the first shortest-distance and epsilon feasibility check."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tally import distances, display, optimal_graph, parse, product

rows = [
    ("s", "q", "", "!", "0.1"), ("q", "q", "", "?", 0),
    ("q", "f", "a", "A", "0.2"), ("s", "f", "a", "B", "0.3"),
    ("s", "f", "a", "D", "0.300000001"),
]
model = {"start": "s", "final": {"f": 0}, "arcs": [
    dict(id=str(i), src=s, dst=t, read=a, write=b, cost=w)
    for i, (s, t, a, b, w) in enumerate(rows)
]}
origin, forward, reverse = product(*parse(model), "a")
distance = distances(reverse)
tight, _, _, _ = optimal_graph(origin, forward, distance)
ids = sorted(e.arc.id for edges in tight.values() for e in edges if e.arc)
print("word=a optimum=" + display(distance[origin]))
print("tight user arcs:", ids)
assert display(distance[origin]) == "0.3" and ids == ["0", "1", "2", "3"]
