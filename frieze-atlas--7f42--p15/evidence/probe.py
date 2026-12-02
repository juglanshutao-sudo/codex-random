"""V0, exercise the three representations on an asymmetric hexagon."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frieze import build_rows, degrees, edge_indices, labels, peel

vertices = labels(list("ABCDEF"))
edges = edge_indices(vertices, [["A", "C"], ["C", "F"], ["C", "E"]])
q = degrees(vertices, edges)
proof = peel(vertices, q)
rows = build_rows(q)
assert q == [2, 1, 4, 1, 2, 2]
assert rows[-2:] == [[1]*6, [0]*6]
assert sorted(tuple(sorted((vertices.index(a), vertices.index(b))))
              for a, _, b in proof["ears"]) == edges
print("vertices", vertices, "quiddity", q)
print("ears", proof)
for d, row in enumerate(rows):
    print(d, row)
