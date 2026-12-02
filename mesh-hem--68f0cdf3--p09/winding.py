"""Resolve face winding constraints on two-face edges of an OBJ polygon mesh."""
from collections import Counter, defaultdict, deque


def conflict_cycle(left, right, edge, parent):
    """The tree arms to the common ancestor plus one contradictory edge."""
    left_faces = [left]
    left_edges = []
    while left_faces[-1] in parent:
        prev, side = parent[left_faces[-1]]
        left_faces.append(prev)
        left_edges.append(side)
    ancestors = {face: i for i, face in enumerate(left_faces)}
    right_faces = [right]
    right_edges = []
    while right_faces[-1] not in ancestors:
        prev, side = parent[right_faces[-1]]
        right_faces.append(prev)
        right_edges.append(side)
    cut = ancestors[right_faces[-1]]
    return {'faces': left_faces[:cut+1] + right_faces[-2::-1] + [left],
            'edges': [list(s) for s in left_edges[:cut] + right_edges[::-1] + [edge]]}


def components(polygons, edges):
    graph = defaultdict(list)
    cuts = defaultdict(list)
    boundary = Counter()
    for edge, uses in edges.items():
        if len(uses) == 1:
            boundary[uses[0][0]] += 1
        elif len(uses) > 2:
            for face, _, _ in uses:
                cuts[face].append(edge)
        else:
            (a, origin, _), (b, other_origin, _) = uses
            change = origin == other_origin
            graph[a].append((b, change, edge))
            graph[b].append((a, change, edge))

    result = []
    parity = {}
    for root in sorted(polygons):
        if root in parity:
            continue
        parity[root] = False
        queue = deque([root])
        parent = {}
        members = []
        witness = None
        while queue:
            face = queue.popleft()
            members.append(face)
            for neighbor, change, edge in graph[face]:
                required = parity[face] ^ change
                if neighbor not in parity:
                    parity[neighbor] = required
                    parent[neighbor] = (face, edge)
                    queue.append(neighbor)
                elif parity[neighbor] != required and witness is None:
                    witness = conflict_cycle(face, neighbor, edge, parent)

        members.sort()
        flip = None
        status = 'conflict'
        if witness is None:
            ones = sum(parity[f] for f in members)
            minority = ones <= len(members) - ones
            flip = [f for f in members if parity[f] == minority]
            status = 'repairable' if flip else 'consistent'
        cut_edges = sorted({e for face in members for e in cuts[face]})
        result.append({'faces': members, 'status': status, 'flip_faces': flip,
                       'boundary_edges': sum(boundary[f] for f in members),
                       'nonmanifold_edges': [list(e) for e in cut_edges],
                       'conflict_cycle': witness})
    return result
