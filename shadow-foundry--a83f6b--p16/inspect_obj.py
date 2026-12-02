"""Validate the unit-quad OBJ profile using three independent solid scan directions."""
from collections import defaultdict
from itertools import pairwise


def read_faces(obj, size):
    vertices, faces = [], []
    for number, line in enumerate(obj.splitlines(), 1):
        fields = line.split()
        if not fields or fields[0].startswith("#") or fields[0] == "o":
            continue
        if fields[0] == "v" and len(fields) == 4:
            point = tuple(map(int, fields[1:]))
            if any(value < 0 or value > limit for value, limit in zip(point, size)):
                raise ValueError(f"vertex outside drawing box on line {number}")
            vertices.append(point)
        elif fields[0] == "f" and len(fields) == 5:
            indices = list(map(int, fields[1:]))
            if any(i < 1 or i > len(vertices) for i in indices):
                raise ValueError(f"invalid face index on line {number}")
            faces.append(tuple(vertices[i - 1] for i in indices))
        else:
            raise ValueError(f"unsupported OBJ record on line {number}")
    if len(set(vertices)) != len(vertices):
        raise ValueError("vertices in this profile must be shared")
    return vertices, faces


def inspect(obj, size):
    vertices, faces = read_faces(obj, size)
    scans = [defaultdict(list) for _ in range(3)]
    edge_uses = defaultdict(int)
    links = defaultdict(lambda: defaultdict(set))
    for face in faces:
        if len(set(face)) != 4:
            raise ValueError("repeated corner in quad")
        steps = []
        for i, (a, b) in enumerate(pairwise((*face, face[0]))):
            step = tuple(y-x for x, y in zip(a, b))
            if sum(map(abs, step)) != 1:
                raise ValueError("face edges must have unit length")
            steps.append(step)
            edge_uses[tuple(sorted((a, b)))] += 1
            before = face[i-1]
            links[a][before].add(b)
            links[a][b].add(before)
        u, v = steps[:2]
        normal = (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0])
        if sum(map(abs, normal)) != 1:
            raise ValueError("degenerate quad")
        axis = next(i for i in range(3) if normal[i])
        lo = tuple(map(min, zip(*face)))
        fixed = tuple(value for i, value in enumerate(lo) if i != axis)
        scans[axis][fixed].append((lo[axis], normal[axis]))

    # A scan enters at a minus normal, exits at a plus normal. Reconstruct the
    # occupied intervals independently for x, y and z to catch open or flipped faces.
    solids = []
    for axis, rays in enumerate(scans):
        cells = set()
        for fixed, crossings in rays.items():
            crossings.sort()
            if (len(crossings) % 2 or len({p for p, _ in crossings}) != len(crossings)
                    or any(sign != (-1 if i % 2 == 0 else 1) for i, (_, sign) in enumerate(crossings))):
                raise ValueError(f"inconsistent oriented crossings on axis {axis}, ray {fixed}")
            for (start, _), (stop, _) in zip(crossings[::2], crossings[1::2]):
                for offset in range(start, stop):
                    cell = list(fixed)
                    cell.insert(axis, offset)
                    cells.add(tuple(cell))
        solids.append(cells)
    if not solids[0] == solids[1] == solids[2]:
        raise ValueError("the three scan directions enclose different solids")

    bad_edges = sum(n != 2 for n in edge_uses.values())
    bad_vertices = 0
    for graph in links.values():
        seen = set()
        todo = [next(iter(graph))]
        while todo:
            node = todo.pop()
            if node not in seen:
                seen.add(node)
                todo.extend(graph[node] - seen)
        if len(seen) != len(graph) or any(len(neighbors) != 2 for neighbors in graph.values()):
            bad_vertices += 1

    w, d, h = size
    projections = {}
    for name, columns, rows, occupied in (
        ("front", w, h, {(x, h-1-z) for x, y, z in solids[0]}),
        ("right", d, h, {(y, h-1-z) for x, y, z in solids[0]}),
        ("top", w, d, {(x, d-1-y) for x, y, z in solids[0]}),
    ):
        projections[name] = ["".join("#" if (c, r) in occupied else "." for c in range(columns)) for r in range(rows)]
    return dict(vertices=len(vertices), faces=len(faces), enclosed_voxels=len(solids[0]),
                closed_two_manifold=bool(faces) and bad_edges == 0 and bad_vertices == 0,
                nonmanifold_edges=bad_edges, nonmanifold_vertices=bad_vertices, projections=projections)
