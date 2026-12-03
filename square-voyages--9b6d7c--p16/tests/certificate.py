"""Independent reconstruction of every exported field from the seven input fields."""
from bisect import bisect_left
from fractions import Fraction as F
from math import gcd

from walker import walk


class CertificateError(ValueError):
    pass


def across(data, sheet, edge):
    perm = data['h' if edge in ('L','R') else 'v']
    return perm[sheet-1] if edge in ('R','U') else perm.index(sheet)+1


def corner_topology(data):
    """Walk around each vertex, turning between seams. No union-find or commutator product."""
    names = ('SW','SE','NE','NW')
    across_corner = ('L','D','R','U')
    n = len(data['h'])
    remaining = {(s,c) for s in range(1,n+1) for c in range(4)}
    vertices, loops, corner_ids = [], [], {}
    while remaining:
        start = min(remaining)
        s,c = start
        ring = []
        while (s,c) in remaining:
            ring.append((s,c))
            remaining.remove((s,c))
            s,c = across(data,s,across_corner[c]), (c+1)%4
        if (s,c) != start or len(ring)%4:
            raise RuntimeError('open corner ring')
        vid = len(vertices)+1
        labels = [f'{s}:{names[c]}' for s,c in sorted(ring)]
        vertices.append({'id':vid,'corners':labels,'angle_turns':len(ring)//4})
        corner_ids.update((label,vid) for label in labels)
        # Each fourth seam returns to a southwest corner. Rotate to the first sheet.
        southwest = [s for s,c in ring if c==0]
        offset = southwest.index(min(southwest))
        loops.append(southwest[offset:]+southwest[:offset])

    # Connected components of the bipartite square/vertex incidence graph.
    incidence = {s: set() for s in range(1,n+1)}
    incident_sheets = {}
    for vertex in vertices:
        vid = vertex['id']
        sheets = {int(label.split(':')[0]) for label in vertex['corners']}
        incident_sheets[vid] = sheets
        for sheet in sheets:
            incidence[sheet].add(vid)
    remaining_sheets = set(incidence)
    components = []
    while remaining_sheets:
        sheets = {min(remaining_sheets)}
        frontier = sheets.copy()
        vids = set()
        while frontier:
            new_vids = {vid for s in frontier for vid in incidence[s]} - vids
            vids.update(new_vids)
            frontier = {s for v in new_vids for s in incident_sheets[v]} - sheets
            sheets.update(frontier)
        remaining_sheets -= sheets
        # Riemann-Hurwitz over a torus. Local degree = number of full corner turns.
        ramification = sum(vertices[v-1]['angle_turns']-1 for v in vids)
        if ramification%2:
            raise RuntimeError('odd ramification on a connected orientable cover')
        components.append({'sheets':sorted(sheets),'vertices':sorted(vids),'chi':-ramification,
                           'genus':1+ramification//2,
                           'commutator_cycles':sorted(loops[v-1] for v in vids)})
    return vertices, components, corner_ids


def first_lap(data, events):
    """Read exact base-time checkpoints from walked local segments on every sheet."""
    d = gcd(data['dx'],data['dy'])
    period = F(1,d)
    word = [edge for time,_,edge,_,_ in events if F(time)<period and edge in ('R','L','U','D')]
    fields = dict(primitive=[data['dx']//d,data['dy']//d], base_period=str(period),
                  word=word, unit_permutation=None, orbit=None)
    if events[-1][2]=='vertex':
        return fields
    permutation = []
    for s in range(1,len(data['h'])+1):
        path = events if s==data['sheet'] else walk(dict(data,sheet=s))
        # At an integral base lap the local coordinate is the interior launch point;
        # the segment containing it identifies the endpoint sheet unambiguously.
        index = bisect_left([F(e[0]) for e in path],period)
        permutation.append(path[index][1])
    finish = F(events[-1][0])/period
    if finish.denominator!=1:
        raise RuntimeError('return is not an integer number of base laps')
    times = [F(e[0]) for e in events]
    orbit = [events[bisect_left(times,k*period)][1] for k in range(int(finish))]
    fields.update(unit_permutation=permutation, orbit=orbit)
    return fields


def check_equal(expected, actual, path, data):
    """Compare JSON types and recursively identify the first mismatching field."""
    def fail():
        raise CertificateError(f'{path}: got {actual!r}, expected {expected!r}; input={data}')

    if type(actual) is not type(expected):
        fail()
    if isinstance(expected,dict):
        if set(actual)!=set(expected):
            raise CertificateError(f'{path}.keys: got {sorted(actual)}, expected {sorted(expected)}; input={data}')
        for key,value in expected.items():
            check_equal(value,actual[key],f'{path}.{key}' if path else key,data)
    elif isinstance(expected,list):
        if len(actual)!=len(expected):
            fail()
        for i,value in enumerate(expected):
            check_equal(value,actual[i],f'{path}[{i}]',data)
    elif actual!=expected:
        fail()


def verify(data, cert):
    events = walk(data)
    vertices, components, corner_ids = corner_topology(data)
    vertex = None
    segments = []
    sheet, point, time = data['sheet'], [F(data['x']), F(data['y'])], F(0)
    for end,event_sheet,edge,px,py in events:
        dest = [F(px),F(py)]
        if event_sheet!=sheet or dest!=[point[0]+(F(end)-time)*data['dx'],
                                       point[1]+(F(end)-time)*data['dy']]:
            raise RuntimeError('inconsistent local integration')
        row = {'t0':str(time),'t1':end,'from':list(map(str,point)),'to':[px,py],'sheet':sheet,'edge':edge}
        point = dest.copy()
        if edge in ('R','L','U','D'):
            sheet = across(data,sheet,edge)
            axis = 0 if edge in ('R','L') else 1
            point[axis] = 1-point[axis]
            row['next_sheet'] = sheet
        elif edge=='return':
            if sheet!=data['sheet'] or dest!=[F(data['x']),F(data['y'])]:
                raise RuntimeError('local walker returned away from launch')
            row['next_sheet'] = sheet
        else:
            corner = ('N' if dest[1] else 'S') + ('E' if dest[0] else 'W')
            vertex = dict(sheet=sheet,corner=corner,**{'class':corner_ids[f'{sheet}:{corner}']})
            row['next_sheet'] = None
        segments.append(row)
        time = F(end)
    expected = dict(input=data,time=events[-1][0],kind=events[-1][2],**first_lap(data,events),
                    vertex=vertex,vertices=vertices,components=components,segments=segments)
    check_equal(expected,cert,'',data)
    return events
