"""Catmull–Clark subdivision of oriented polygon meshes and sparse source stencils."""
from collections import defaultdict
from dataclasses import dataclass
from math import fsum, isfinite


@dataclass
class Mesh:
    points: list
    faces: list


def read_obj(path):
    points, faces = [], []
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            tok = line.partition("#")[0].split()
            if not tok:
                continue
            try:
                if tok[0] == "v":
                    p = tuple(map(float, tok[1:]))
                    if len(p) != 3 or not all(map(isfinite, p)):
                        raise ValueError("expected three finite coordinates")
                    points.append(p)
                elif tok[0] == "f":
                    raw = [int(item.split("/")[0]) for item in tok[1:]]
                    if any(i == 0 or i > len(points) or i < -len(points) for i in raw):
                        raise ValueError("face references an undefined vertex")
                    faces.append(tuple(i - 1 if i > 0 else len(points) + i for i in raw))
                elif tok[0] not in {"vt", "vn", "s", "o", "g", "usemtl", "mtllib", "vp"}:
                    raise ValueError(f"unsupported OBJ record {tok[0]!r}")
            except ValueError as err:
                raise ValueError(f"{path.name}, line {number}: {err}") from err
    return Mesh(points, faces)


def obj_text(mesh):
    rows = ["# Quad Stencil | geometric positions; one-based face indices"]
    rows.extend("v " + " ".join(format(v, ".17g") for v in point) for point in mesh.points)
    rows.extend("f " + " ".join(str(v + 1) for v in face) for face in mesh.faces)
    return "\n".join(rows) + "\n"


def edge(a, b):
    return (a, b) if a < b else (b, a)


def topology(count, faces):
    if not count or not faces:
        raise ValueError("expected vertices and polygon faces")
    incident = [[] for _ in range(count)]
    neighbors = [set() for _ in range(count)]
    boundaries = [[] for _ in range(count)]
    fan_links = [defaultdict(set) for _ in range(count)]
    edges = {}
    for fi, face in enumerate(faces):
        if len(face) < 3 or len(set(face)) != len(face):
            raise ValueError(f"face {fi + 1} needs at least three distinct vertices without repeats")
        for a, b in zip(face, face[1:] + face[:1]):
            if not 0 <= a < count or not 0 <= b < count:
                raise ValueError(f"vertex reference outside bounds in face {fi+1}")
            incident[a].append(fi)
            neighbors[a].add(b)
            neighbors[b].add(a)
            uses = edges.setdefault(edge(a, b), [])
            if len(uses) >= 2:
                raise ValueError(f"nonmanifold edge {a+1}--{b+1}")
            if uses and uses[0][1] == a:
                raise ValueError(f"inconsistent winding on edge {a+1}--{b+1}")
            uses.append((fi, a))

    for (a, b), uses in edges.items():
        if len(uses) == 1:
            boundaries[a].append(b)
            boundaries[b].append(a)
        else:
            first, second = (entry[0] for entry in uses)
            for v in (a, b):
                fan_links[v][first].add(second)
                fan_links[v][second].add(first)
    # A face fan must be one disk or half-disk; checking edge counts alone
    # misses a pair of shells touching only at one vertex.
    for i, fan in enumerate(incident):
        if not fan:
            raise ValueError(f"unused vertex {i+1}")
        seen, stack = set(), [fan[0]]
        while stack:
            fi = stack.pop()
            if fi not in seen:
                seen.add(fi)
                stack.extend(fan_links[i][fi] - seen)
        if len(seen) != len(fan) or len(boundaries[i]) not in (0, 2):
            raise ValueError(f"nonmanifold vertex {i+1}: disconnected or branching face fan")
    return edges, incident, neighbors, boundaries


def combine(terms):
    """Flatten linear combinations directly onto original control IDs."""
    weights = defaultdict(float)
    for multiplier, row in terms:
        if multiplier:
            for i, w in row.items():
                weights[i] += multiplier * w
    return {i: w for i, w in sorted(weights.items()) if w != 0}


def average(rows):
    n = len(rows)
    return combine((1/n, row) for row in rows)


def refine(rows, faces, topo, boundary, creases):
    edges, incident, neighbors, boundaries = topo
    sharp_neighbors = [list(pair) for pair in boundaries]
    for a, b in sorted(creases):
        sharp_neighbors[a].append(b)
        sharp_neighbors[b].append(a)
    face_rows = [average([rows[i] for i in face]) for face in faces]
    edge_rows, edge_ids = [], {}
    for pair, uses in sorted(edges.items()):
        a, b = pair
        terms = [rows[a], rows[b]]
        if len(uses) == 2 and pair not in creases:
            terms.extend(face_rows[fi] for fi, _ in uses)
        edge_ids[pair] = len(rows) + len(edge_rows)
        edge_rows.append(average(terms))

    vertex_rows = []
    for i, fan in enumerate(incident):
        sharp = sharp_neighbors[i]
        if len(sharp) >= 3 or (boundaries[i] and boundary == "corners" and len(fan) == 1):
            new = rows[i]
        elif len(sharp) == 2:
            a, b = sharp
            new = combine([(0.75, rows[i]), (0.125, rows[a]), (0.125, rows[b])])
        else:
            # (F + 2R + (n-3)P)/n; 2R is P plus the mean of its edge neighbors.
            n = len(fan)
            terms = [((n-2)/n, rows[i])]
            terms.extend((1/(n*n), rows[j]) for j in sorted(neighbors[i]))
            terms.extend((1/(n*n), face_rows[f]) for f in fan)
            new = combine(terms)
        vertex_rows.append(new)
    face_offset = len(rows) + len(edge_rows)
    quads = []
    for fi, face in enumerate(faces):
        for j, a in enumerate(face):
            outgoing = edge_ids[edge(a, face[(j+1) % len(face)])]
            incoming = edge_ids[edge(face[j-1], a)]
            quads.append((a, outgoing, face_offset + fi, incoming))
    # Each tagged source edge splits into two child edges at its one shared midpoint.
    children = {edge(v, edge_ids[pair]) for pair in creases for v in pair}
    return vertex_rows + edge_rows + face_rows, quads, children


def evaluate(points, rows):
    result = [tuple(fsum(w * points[i][axis] for i, w in row.items()) for axis in range(3))
              for row in rows]
    if any(not isfinite(a) for p in result for a in p):
        raise ValueError("coordinate overflow during evaluation")
    return result


def subdivide(cage, levels, boundary, creases=(), sharp_levels=0):
    faces = cage.faces
    rows = [{i: 1.0} for i in range(len(cage.points))]
    topo = topology(len(rows), faces)
    for pair in creases:
        if len(topo[0].get(pair, ())) != 2:
            a,b = pair
            raise ValueError(f"crease {a+1}--{b+1} must be a shared interior control edge")
    active = set(creases)
    for level in range(levels):
        if level >= sharp_levels:
            active.clear()
        if sum(map(len, faces)) > 100_000:
            raise ValueError("requested level exceeds the 100,000 output face limit")
        rows, faces, active = refine(rows, faces, topo, boundary, active)
        topo = topology(len(rows), faces)
    return Mesh(evaluate(cage.points, rows), faces), rows
