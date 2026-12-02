"""Replay saved evidence directly on input face corners, with no orientation solver."""
from collections import defaultdict

from surface import MeshError, validate_face


class CertificateError(ValueError):
    """The supplied report makes a claim the source mesh does not support."""


def require(condition, message):
    if not condition:
        raise CertificateError(message)


def same(actual, expected):
    # Python considers True == 1. Report IDs, flags and counts have distinct types.
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(same(a,b) for a,b in zip(actual,expected))
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(same(actual[k],v) for k,v in expected.items())
    return actual == expected


def fields(record, context, **observations):
    require(isinstance(record,dict), f'{context} must be an object')
    for key,value in observations.items():
        require(key in record and same(record[key],value), f'{context}.{key} disagrees with the mesh')


class FaceSets:
    """Disjoint sets on original face IDs. Union by size with path compression."""
    def __init__(self, ids):
        self.parent = {i:i for i in ids}
        self.size = {i:1 for i in self.parent}

    def root(self, i):
        while i != self.parent[i]:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def merge(self, a, b):
        a, b = self.root(a), self.root(b)
        if a == b:
            return
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]

    def groups(self):
        buckets = defaultdict(list)
        for i in self.parent:
            buckets[self.root(i)].append(i)
        return sorted(sorted(group) for group in buckets.values())


def check_boundary(loops, edges, context):
    require(isinstance(loops,list), f'{context}.boundary_loops must be a list')
    left = set(edges)
    for loop in loops:
        require(isinstance(loop,list) and len(loop)>=4 and all(type(v) is int for v in loop),
                f'{context}: malformed boundary loop')
        require(loop[0]==loop[-1] and len(set(loop))==len(loop)-1, f'{context}: loop is not a simple cycle')
        for a,b in zip(loop,loop[1:]):
            e = tuple(sorted((a,b)))
            require(e in left, f'{context}: repeated or non-boundary edge {e}')
            left.remove(e)
    require(not left, f'{context}: boundary loops omit {len(left)} edges')


def check_orientation(c, ids, entries, context):
    require(type(c.get('orientable')) is bool, f'{context}.orientable must be boolean')
    if c['orientable']:
        fields(c,context,conflict_cycle=None)
        flips = c.get('flip_faces')
        require(isinstance(flips,list) and all(type(f) is int for f in flips),
                f'{context}: malformed face-flip list')
        flipped = set(flips)
        require(len(flipped)==len(flips) and flipped.issubset(ids), f'{context}: illegal face-flip IDs')
        for e,uses in entries.items():
            if len(uses)==2:
                (a,forward_a),(b,forward_b) = uses
                require((forward_a ^ (a in flipped)) != (forward_b ^ (b in flipped)),
                        f'{context}: flips leave edge {e} inconsistently wound')
        return
    fields(c,context,flip_faces=None,genus=None)
    path = c.get('conflict_cycle')
    require(isinstance(path,list) and path, f'{context}: missing orientation conflict circuit')
    parity = 0
    previous = None
    for step in path:
        require(isinstance(step,dict), f'{context}: malformed circuit step')
        a, b, e = step.get('from'), step.get('to'), step.get('edge')
        require(type(a) is int and type(b) is int and a != b and
                isinstance(e,list) and len(e)==2 and all(type(v) is int for v in e),
                f'{context}: malformed circuit endpoints')
        if previous is not None:
            require(a==previous, f'{context}: disconnected circuit at face {a}')
        uses = entries.get(tuple(e),[])
        directions = dict(uses)
        require(len(uses)==2 and a in directions and b in directions,
                f'{context}: faces {a},{b} do not meet across reported edge {e}')
        required = int(directions[a]==directions[b])
        fields(step,context+'.conflict_cycle',xor=required)
        parity ^= required
        previous = b
    require(previous==path[0]['from'] and parity==1, f'{context}: circuit must close with odd parity')


def replay(faces, count, source_format, face_lines, report):
    """Validate topology, defects, provenance rows, and alternative valid witnesses."""
    if not isinstance(faces,list):
        raise MeshError('faces must be an array')
    n = len(faces)
    connected, sheets = FaceSets(range(n)), FaceSets(range(n))
    by_vertex = defaultdict(list)
    by_edge = defaultdict(list)
    by_ring = defaultdict(list)
    radial = defaultdict(list)
    for f, face in enumerate(faces):
        validate_face(face,count,f'face {f}')
        ring = []
        for i,a in enumerate(face):
            b = face[i-1]
            e = tuple(sorted((a,b)))
            ring.append(e)
            if by_vertex[a]:
                connected.merge(f,by_vertex[a][0])
            by_vertex[a].append(f)
            if by_edge[e]:
                sheets.merge(f,by_edge[e][0][0])
            else:
                radial[a].append(e)
                radial[b].append(e)
            by_edge[e].append((f, b<a))  # directed input corner runs b -> a
        # A simple undirected cycle's edge set uniquely specifies the ring up to reversal.
        by_ring[frozenset(ring)].append(f)

    if count is None:
        count = max(by_vertex,default=-1)+1
    used = sorted(by_vertex)
    ranges = [[a+1,b-1] for a,b in zip([-1]+used,used+[count]) if b-a>1]
    fields(report,'report',schema='hemisphere/1',index_base=0,face_count=n,
           vertex_count=count,unused_vertex_count=count-len(used),unused_vertex_ranges=ranges,
           format=source_format,face_lines=face_lines)
    groups = connected.groups()
    comps = report.get('components')
    require(isinstance(comps,list) and len(comps)==len(groups), 'incorrect component count')

    group_of = {f:k for k,ids in enumerate(groups) for f in ids}
    edges = [dict() for _ in groups]
    vertices = [[] for _ in groups]
    duplicates = [[] for _ in groups]
    subgroups = [[] for _ in groups]
    for e,uses in by_edge.items():
        edges[group_of[uses[0][0]]][e] = uses
    for v in used:
        vertices[group_of[by_vertex[v][0]]].append(v)
    for candidates in by_ring.values():
        if len(candidates)>1:
            duplicates[group_of[candidates[0]]].append(candidates)
    for sheet in sheets.groups():
        subgroups[group_of[sheet[0]]].append(sheet)

    for k,(ids,c) in enumerate(zip(groups,comps)):
        ctx = f'component {k}'
        incident = edges[k]
        boundary = sorted(e for e,uses in incident.items() if len(uses)==1)
        bad_edges = [dict(edge=list(e),faces=[f for f,_ in incident[e]])
                     for e in sorted(incident) if len(incident[e])>2]
        bad_vertices = []
        for v in vertices[k]:
            sectors = FaceSets(by_vertex[v])
            ends, branches = [], []
            for e in radial[v]:
                other = e[0] if e[1]==v else e[1]
                uses = incident[e]
                if len(uses)==1:
                    ends.append(other)
                if len(uses)>2:
                    branches.append([other,len(uses)])
                for f,_ in uses[1:]:
                    sectors.merge(uses[0][0],f)
            fans = sectors.groups()
            if len(fans)!=1 or branches or len(ends) not in (0,2):
                bad_vertices.append(dict(vertex=v,fans=fans,degree_one=sorted(ends),
                                         branch_degrees=sorted(branches)))
        accepted = not (bad_edges or bad_vertices or duplicates[k])
        chi = len(vertices[k])-len(incident)+len(ids)
        fields(c,ctx,face_ids=ids,V=len(vertices[k]),E=len(incident),F=len(ids),chi=chi,
               manifold=accepted,bad_vertices=bad_vertices,bad_edges=bad_edges,
               duplicate_face_groups=duplicates[k],boundary_edges=[list(e) for e in boundary],
               edge_connected_sheets=subgroups[k])
        if accepted:
            check_boundary(c.get('boundary_loops'),boundary,ctx)
            check_orientation(c,set(ids),incident,ctx)
            if c['orientable']:
                numerator = 2-chi-len(c['boundary_loops'])
                require(numerator>=0 and numerator%2==0, f'{ctx}: invalid genus numerator')
                fields(c,ctx,genus=numerator//2)
        else:
            fields(c,ctx,genus=None,orientable=None,flip_faces=None,conflict_cycle=None,boundary_loops=None)
    return dict(verified=True,faces=n,components=len(groups))
