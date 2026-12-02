"""Combinatorial diagnostics on simple indexed polygons, independent of coordinates."""
from collections import defaultdict, deque


class MeshError(ValueError):
    """Input lies outside the simple indexed-polygon contract."""


def validate_face(face, count, location):
    if not isinstance(face, (list, tuple)) or len(face) < 3:
        raise MeshError(f"{location}: expected a ring with at least three indices")
    for vertex in face:
        if type(vertex) is not int or vertex < 0:
            raise MeshError(f"{location}: expected a nonnegative integer, got {vertex!r}")
        if count is not None and vertex >= count:
            raise MeshError(f"{location}: vertex {vertex} exceeds the declared range 0..{count - 1}")
    if len(set(face)) != len(face):
        raise MeshError(f"{location}: repeated index in face (closing vertex is implicit)")


def edge(a, b):
    return (a, b) if a < b else (b, a)


def ring_key(face):
    # Simplicity guarantees one occurrence of the smallest vertex.
    i = face.index(min(face))
    forward = tuple(face[i:]) + tuple(face[:i])
    return min(forward, (forward[0],) + forward[:0:-1])


def partitions(labels, memberships, incident):
    """Components of a bipartite incidence graph, restricted to its label side.

    Each item (vertex or edge) expands its bucket once, even at a large weld.
    """
    result = []
    seen = set()
    visited_items = set()
    for seed in labels:
        if seed in seen:
            continue
        group = []
        stack = [seed]
        seen.add(seed)
        while stack:
            f = stack.pop()
            group.append(f)
            for item in memberships[f]:
                if item in visited_items:
                    continue
                visited_items.add(item)
                for neighbor in incident[item]:
                    if neighbor not in seen:
                        seen.add(neighbor)
                        stack.append(neighbor)
        result.append(sorted(group))
    return result


def inspect_link(vertex, corners):
    """A corner (face, previous, next) contributes a single *multigraph* arc."""
    links = defaultdict(list)
    for f, previous, following in corners:
        links[previous].append((following, f))
        links[following].append((previous, f))
    fans = []
    seen = set()
    for start in links:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        patch = set()
        while stack:
            v = stack.pop()
            for neighbor, f in links[v]:
                patch.add(f)
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        fans.append(sorted(patch))
    branching = [[v, len(arcs)] for v, arcs in links.items() if len(arcs) > 2]
    ends = sorted(v for v, arcs in links.items() if len(arcs) == 1)
    if len(fans) != 1 or branching or len(ends) not in (0, 2):
        return dict(vertex=vertex, fans=sorted(fans), degree_one=ends,
                    branch_degrees=sorted(branching))
    return None


def boundary_loops(boundary):
    """A manifold boundary graph has degree two. Start at each loop's least ID."""
    adj = defaultdict(list)
    for a, b in boundary:
        adj[a].append(b)
        adj[b].append(a)
    loops = []
    seen = set()
    for start in sorted(adj):
        if start in seen:
            continue
        loop = [start]
        previous, now = start, min(adj[start])
        while now != start:
            loop.append(now)
            a, b = adj[now]
            previous, now = now, b if a == previous else a
        seen.update(loop)
        loops.append(loop + [start])
    return loops


def cycle_witness(a, b, closing_edge, parity, parent):
    """Tree path from a to b, then one inconsistent dual edge back to a."""
    def to_root(start):
        path = [start]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]][0])
        return path

    pa, pb = to_root(a), to_root(b)
    while pa and pb and pa[-1] == pb[-1]:
        common = pa.pop()
        pb.pop()
    route = pa + [common] + list(reversed(pb))
    steps = []
    for u, v in zip(route, route[1:]):
        child = u if parent[u] is not None and parent[u][0] == v else v
        _, e, p = parent[child]
        steps.append({'from':u,'to':v,'edge':list(e),'xor':p})
    steps.append({'from':b,'to':a,'edge':list(closing_edge),'xor':parity})
    return steps


def orientation(group, edges, halfedges):
    dual = defaultdict(list)
    for e in edges:
        entries = halfedges[e]
        if len(entries) == 2:
            (a, direction_a), (b, direction_b) = entries
            parity = int(direction_a == direction_b)
            dual[a].append((b, e, parity))
            dual[b].append((a, e, parity))
    seed = group[0]
    assigned = {seed:0}
    parent = {seed:None}
    queue = deque([seed])
    while queue:
        a = queue.popleft()
        for b, e, parity in dual[a]:
            expected = assigned[a] ^ parity
            if b not in assigned:
                assigned[b] = expected
                parent[b] = (a, e, parity)
                queue.append(b)
            elif assigned[b] != expected:
                return None, cycle_witness(a, b, e, parity, parent)
    assert len(assigned) == len(group)  # A connected manifold has one edge-connected sheet.
    invert = sum(assigned.values()) > len(group)//2
    return [f for f in group if assigned[f] != invert], None


def analyze(faces, vertex_count=None):
    """Return a JSON-serializable report. Face and vertex IDs are zero-based."""
    if not isinstance(faces, (list, tuple)):
        raise MeshError("faces must be an array")
    if vertex_count is not None and (type(vertex_count) is not int or vertex_count < 0):
        raise MeshError("vertex_count must be a nonnegative integer")

    corners = defaultdict(list)
    vertex_faces = defaultdict(list)
    halfedges = defaultdict(list)
    rings = defaultdict(list)
    face_keys = []
    face_edges = []
    for f, face in enumerate(faces):
        validate_face(face, vertex_count, f"face {f}")
        key = ring_key(face)
        rings[key].append(f)
        face_keys.append(key)
        edges = []
        for i, a in enumerate(face):
            b = face[(i + 1) % len(face)]
            e = edge(a, b)
            edges.append(e)
            halfedges[e].append((f, a < b))
            vertex_faces[a].append(f)
            corners[a].append((f, face[i-1], b))
        face_edges.append(edges)

    edge_faces = {e:[entry[0] for entry in items] for e, items in halfedges.items()}
    components = []
    for group in partitions(range(len(faces)), faces, vertex_faces):
        vertices = sorted({v for f in group for v in faces[f]})
        edges = sorted({e for f in group for e in face_edges[f]})
        bad_edges = [dict(edge=list(e), faces=edge_faces[e]) for e in edges if len(edge_faces[e])>2]
        bad_vertices = []
        for v in vertices:
            issue = inspect_link(v, corners[v])
            if issue:
                bad_vertices.append(issue)
        duplicates = []
        for f in group:
            ids = rings[face_keys[f]]
            if f == ids[0] and len(ids) > 1:
                duplicates.append(ids)
        boundary = [e for e in edges if len(edge_faces[e]) == 1]
        manifold = not (bad_edges or bad_vertices or duplicates)
        chi = len(vertices) - len(edges) + len(group)
        loops = flips = conflict = orientable = genus = None
        if manifold:
            loops = boundary_loops(boundary)
            flips, conflict = orientation(group, edges, halfedges)
            orientable = conflict is None
            if orientable:
                twice_genus = 2 - len(loops) - chi
                assert twice_genus >= 0 and twice_genus % 2 == 0
                genus = twice_genus // 2
        components.append(dict(face_ids=group, V=len(vertices), E=len(edges), F=len(group), chi=chi,
                               manifold=manifold, orientable=orientable, genus=genus,
                               boundary_edges=[list(e) for e in boundary], boundary_loops=loops,
                               flip_faces=flips, conflict_cycle=conflict, bad_edges=bad_edges,
                               bad_vertices=bad_vertices, duplicate_face_groups=duplicates,
                               edge_connected_sheets=partitions(group, face_edges, edge_faces)))

    if vertex_count is None:
        vertex_count = max(corners, default=-1) + 1
    unused = []
    previous = -1
    for v in sorted(corners):
        if v > previous + 1:
            unused.append([previous + 1, v - 1])
        previous = v
    if previous + 1 < vertex_count:
        unused.append([previous + 1, vertex_count-1])
    return dict(schema='hemisphere/1', index_base=0, vertex_count=vertex_count, face_count=len(faces),
                unused_vertex_count=vertex_count-len(corners), unused_vertex_ranges=unused,
                components=components)
