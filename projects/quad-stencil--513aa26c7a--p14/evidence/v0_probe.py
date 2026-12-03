"""Single-face prototype. Read the square and emit both first refinement meshes."""
import json
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "fixtures/square.obj"
lines = source.read_text().splitlines()
cage = [tuple(map(float, s.split()[1:])) for s in lines if s.startswith("v ")]
face = [int(i) - 1 for i in next(s for s in lines if s.startswith("f ")).split()[1:]]
n = len(face)
points = [cage[i] for i in face]
edges = [tuple((a + b) / 2 for a, b in zip(p, points[(i + 1) % n])) for i, p in enumerate(points)]
center = tuple(sum(axis) / n for axis in zip(*points))
quads = [[i + 1, n + i + 1, 2 * n + 1, n + (i - 1) % n + 1] for i in range(n)]
meshes = {}
for policy in ("smooth", "corners"):
    old = points
    if policy == "smooth":
        old = [tuple((a + 6 * b + c) / 8 for a, b, c in zip(points[i-1], p, points[(i+1) % n]))
               for i, p in enumerate(points)]
    meshes[policy] = {"xyz": old + edges + [center], "quads": quads}
assert meshes["smooth"]["xyz"][0] == (0.125, 0.125, 0)
assert meshes["corners"]["xyz"][0] == (0, 0, 0)
assert len(meshes["corners"]["xyz"]) == 9 and len(quads) == 4
print(json.dumps(meshes, indent=2))
