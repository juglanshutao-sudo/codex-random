"""Exact lifts on a finite union of unit squares, glued by translations."""
from fractions import Fraction as F
from math import gcd
import re


class Invalid(ValueError):
    pass


def check(data):
    fields = {'h', 'v', 'sheet', 'x', 'y', 'dx', 'dy'}
    if type(data) is not dict or set(data) != fields:
        raise Invalid('请提供 h、v、sheet、x、y、dx、dy 七个字段。')
    h, v = data['h'], data['v']
    if type(h) is not list or not 1 <= len(h) <= 24:
        raise Invalid('方格数须在 1 至 24 之间。')
    n = len(h)
    for name, perm in [('h', h), ('v', v)]:
        if (type(perm) is not list or len(perm) != n or
                any(type(i) is not int for i in perm) or sorted(perm) != list(range(1, n+1))):
            raise Invalid(f'{name} 须按顺序列出 1 至 {n} 的每个编号，各恰好一次。')
    sheet, dx, dy = (data[k] for k in ('sheet', 'dx', 'dy'))
    if type(sheet) is not int or not 1 <= sheet <= n:
        raise Invalid(f'起始方格须是 1 至 {n} 的整数。')
    if any(type(k) is not int or abs(k) > 32 for k in (dx, dy)) or dx == dy == 0:
        raise Invalid('方向分量须是 −32 至 32 的整数，且至少一个非零。')
    coords = []
    for key in ('x', 'y'):
        value = data[key]
        if type(value) is not str or not re.fullmatch(r'[0-9]{1,9}(?:/[0-9]{1,9})?', value):
            raise Invalid(f'{key} 须为分数字符串，如 1/3，分子分母各至多九位。')
        try:
            coord = F(value)
        except ZeroDivisionError as err:
            raise Invalid(f'{key} 的分母须非零。') from err
        if not 0 < coord < 1:
            raise Invalid(f'{key} 必须严格位于 0 与 1 之间。')
        coords.append(coord)
    return h, v, sheet, *coords, dx, dy


def inverse(perm):
    inv = [0] * len(perm)
    for i, j in enumerate(perm, 1):
        inv[j-1] = i
    return inv


def cycles(perm):
    unseen = set(range(1, len(perm)+1))
    result = []
    while unseen:
        s = min(unseen)
        cycle = []
        while s in unseen:
            cycle.append(s)
            unseen.remove(s)
            s = perm[s-1]
        result.append(cycle)
    return result


def topology(h, v, maps):
    n = len(h)
    # CCW indices SW, SE, NE, NW. Match ends by translation along each seam.
    parents = list(range(4*n))

    def root(k):
        while parents[k] != k:
            parents[k] = parents[parents[k]]
            k = parents[k]
        return k

    def glue(i, a, j, b):
        parents[root(4*i+a)] = root(4*(j-1)+b)

    for i, (right, up) in enumerate(zip(h, v)):
        glue(i, 1, right, 0)
        glue(i, 2, right, 3)
        glue(i, 3, up, 0)
        glue(i, 2, up, 1)
    groups = {}
    for k in range(4*n):
        groups.setdefault(root(k), []).append(k)
    corners = ['SW', 'SE', 'NE', 'NW']
    vertices = []
    lookup = {}
    for vid, group in enumerate(groups.values(), 1):
        labels = [f'{k//4+1}:{corners[k%4]}' for k in group]
        vertices.append({'id':vid, 'corners':labels, 'angle_turns':len(group)//4})
        for label in labels:
            lookup[label] = vid
    comm = []
    for s in range(1, n+1):
        for e in 'LDRU':
            s = maps[e][s-1]
        comm.append(s)
    cc = cycles(comm)
    remaining = set(range(1, n+1))
    components = []
    while remaining:
        todo, sheets = [min(remaining)], set()
        while todo:
            s = todo.pop()
            if s in sheets:
                continue
            sheets.add(s)
            todo.extend([h[s-1], v[s-1]])
        remaining -= sheets
        vids = sorted({lookup[f'{s}:{c}'] for s in sheets for c in corners})
        cs = [cycle for cycle in cc if cycle[0] in sheets]
        chi = len(vids)-len(sheets)
        if len(cs) != len(vids) or chi % 2:
            raise ArithmeticError('topology invariants disagree')
        components.append({'sheets':sorted(sheets), 'vertices':vids, 'chi':chi,
                           'genus':1-chi//2, 'commutator_cycles':cs})
    return {'components':components, 'vertices':vertices}, lookup


def axis_events(start, speed, positive, negative):
    if speed > 0:
        return [((k-start)/speed, positive) for k in range(1, speed+1)]
    return [((k-start)/speed, negative) for k in range(0, speed, -1)]


def unit_flight(x, y, a, b):
    """Intersect an unfolded primitive flight with lattice lines; merge exact ties."""
    edges = {}
    for t, e in axis_events(x,a,'R','L') + axis_events(y,b,'U','D'):
        edges[t] = edges.get(t, '') + e
    result = []
    for t, e in sorted(edges.items()):
        point = [(x+a*t) % 1, (y+b*t) % 1]
        if 'R' in e:
            point[0] = F(1)
        if 'U' in e:
            point[1] = F(1)
        result.append((t, e, tuple(point)))
        if len(e) == 2:
            break
    return result


def solve(data):
    h, v, sheet, x, y, dx, dy = check(data)
    maps = {'R':h, 'L':inverse(h), 'U':v, 'D':inverse(v)}
    topo, lookup = topology(h, v, maps)
    speed = gcd(dx, dy)
    a, b = dx//speed, dy//speed
    events = unit_flight(x, y, a, b)
    tie = len(events[-1][1]) == 2
    word = [e for _, e, _ in events if len(e) == 1]
    perm, orbit = None, [sheet]
    if not tie:
        perm = []
        for start in range(1,len(h)+1):
            s = start
            for e in word:
                s = maps[e][s-1]
            perm.append(s)
        while perm[orbit[-1]-1] != sheet:
            orbit.append(perm[orbit[-1]-1])
    segments = []
    s, time, point = sheet, F(0), (x,y)

    def segment(end, dest, edge, next_sheet):
        segments.append({'t0':str(time),'t1':str(end),'sheet':s,
                         'from':list(map(str,point)), 'to':list(map(str,dest)),
                         'edge':edge, 'next_sheet':next_sheet})

    vertex = None
    for lap in range(len(orbit)):
        for t, edge, dest in events:
            end = (lap+t)/speed
            if len(edge) == 2:
                corner = ('N' if 'U' in edge else 'S') + ('E' if 'R' in edge else 'W')
                vertex = {'sheet':s, 'corner':corner, 'class':lookup[f'{s}:{corner}']}
                segment(end, dest, 'vertex', None)
                time = end
                break
            next_sheet = maps[edge][s-1]
            segment(end, dest, edge, next_sheet)
            px, py = dest
            if edge in 'RL':
                px = 1-px
            else:
                py = 1-py
            time, point, s = end, (px,py), next_sheet
    if not tie:
        end = F(len(orbit), speed)
        segment(end, (x,y), 'return', sheet)
        time = end
    return {'input':data, 'kind':'vertex' if tie else 'return', 'time':str(time),
            'primitive':[a,b], 'base_period':str(F(1,speed)), 'word':word,
            'unit_permutation':perm, 'orbit':None if tie else orbit,
            'vertex':vertex, **topo, 'segments':segments}
