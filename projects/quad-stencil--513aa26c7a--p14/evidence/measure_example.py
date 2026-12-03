"""Audit the shipped bundle independently of the subdivision implementation."""
import collections
import json
import math
from pathlib import Path

project = Path(__file__).resolve().parents[1]

def parse_mesh(path):
    data = [line.split() for line in path.read_text().splitlines() if line.strip()]
    return ([list(map(float, r[1:])) for r in data if r[0] == "v"],
            [list(map(int, r[1:])) for r in data if r[0] == "f"])

control, _ = parse_mesh(project / "fixtures/cube.obj")
points, faces = parse_mesh(project / "example/mesh.obj")
rows = json.loads((project / "example/stencils.json").read_text())["weights"]
errors = []
for p, row in zip(points, rows, strict=True):
    rebuilt = [sum(control[i-1][k]*w for i,w in row) for k in range(3)]
    errors.append(math.dist(p, rebuilt))
edges = collections.defaultdict(list)
for face in faces:
    for a,b in zip(face,face[1:]+face[:1]):
        edges[tuple(sorted((a,b)))].append(a < b)
measured = {
    "vertices": len(points), "quads": sum(len(f) == 4 for f in faces), "edges": len(edges),
    "oppositely_oriented_shared_edges": sum(sorted(d) == [False,True] for d in edges.values()),
    "largest_reconstruction_distance": max(errors),
    "largest_affine_sum_error": max(abs(sum(w for _,w in r)-1) for r in rows),
    "first_vertex": points[0], "first_stencil": rows[0]
}
assert (len(points), len(faces), len(edges)) == (98, 96, 192)
assert measured["oppositely_oriented_shared_edges"] == 192
assert max(errors) < 1e-13 and measured["largest_affine_sum_error"] < 1e-13
print(json.dumps(measured, indent=2))
