"""Combinatorial audit on simple, ordered polygons using OBJ's original IDs."""
from collections import defaultdict

import winding


def edge_key(a, b):
    return (a, b) if a < b else (b, a)


def boundary_chains(boundary):
    neighbors = defaultdict(list)
    available = set(boundary)
    for a, b in sorted(available):
        neighbors[a].append(b)
        neighbors[b].append(a)

    def walk(start, step):
        path = [start, step]
        available.remove(edge_key(start, step))
        while step != start and len(neighbors[step]) == 2:
            left, right = neighbors[step]
            next_step = right if left == path[-2] else left
            available.remove(edge_key(step, next_step))
            path.append(next_step)
            step = next_step
        return {'vertices': path, 'closed': step == start}

    chains = []
    for start in sorted(neighbors):
        if len(neighbors[start]) != 2:
            for step in neighbors[start]:
                if edge_key(start, step) in available:
                    chains.append(walk(start, step))
    for a, b in sorted(available):
        if (a, b) in available:
            chains.append(walk(a, b))
    return chains


def canonical_face(vertices):
    # Input faces have unique vertex IDs, so the minimum has one cyclic position.
    start = vertices.index(min(vertices))
    ring = vertices[start:] + vertices[:start]
    return tuple(min(ring, ring[:1] + ring[:0:-1]))


def vertex_fans(corners):
    # Each polygon corner is one link edge between its two neighboring vertices.
    link = defaultdict(list)
    for face, prev_vertex, next_vertex in corners:
        link[prev_vertex].append((next_vertex, face))
        link[next_vertex].append((prev_vertex, face))
    degrees = [len(uses) for uses in link.values()]
    pending = set(link)
    fans = []
    while pending:
        start = pending.pop()
        stack = [start]
        faces = set()
        while stack:
            for neighbor, face in link[stack.pop()]:
                faces.add(face)
                if neighbor in pending:
                    pending.remove(neighbor)
                    stack.append(neighbor)
        fans.append(sorted(faces))
    if len(fans) > 1 or max(degrees) > 2 or degrees.count(1) not in (0, 2):
        return sorted(fans)
    return []


def analyze(polygons):
    """polygons maps one-based source face IDs to lists of distinct vertex IDs."""
    edges = defaultdict(list)
    corners = defaultdict(list)
    repetitions = defaultdict(list)
    for face, ring in polygons.items():
        repetitions[canonical_face(ring)].append(face)
        for i, a in enumerate(ring):
            b = ring[(i + 1) % len(ring)]
            corners[a].append((face, ring[i - 1], b))
            edges[edge_key(a, b)].append([face, a, b])

    boundary = []
    problems = []
    for (a, b), uses in sorted(edges.items()):
        if len(uses) == 1:
            kind = 'boundary'
            boundary.append((a, b))
        elif len(uses) > 2:
            kind = 'nonmanifold'
        elif uses[0][1] == uses[1][1]:
            kind = 'same_direction'
        else:
            continue
        problems.append({'vertices': [a, b], 'kind': kind, 'uses': uses})

    singular = []
    for vertex, incident in sorted(corners.items()):
        fans = vertex_fans(incident)
        if fans:
            singular.append({'vertex': vertex, 'fans': fans})
    return {
        'edge_count': len(edges), 'problem_edges': problems,
        'boundary_chains': boundary_chains(boundary),
        'duplicate_faces': [ids for ids in repetitions.values() if len(ids) > 1],
        'singular_vertices': singular,
        'orientation': {'components': winding.components(polygons, edges)},
    }
