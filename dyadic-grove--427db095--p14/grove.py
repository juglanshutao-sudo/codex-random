"""A grounded multigraph. A bit mask denotes the surviving, supported edges."""
from collections import defaultdict
from dataclasses import dataclass, asdict
from fractions import Fraction
import re

from dyadic import LIMIT, make_word, simplest, stalk_value

GENERAL_LIMIT = 12
NAME = re.compile(r'[A-Za-z0-9_.-]{1,96}\Z')


@dataclass(frozen=True)
class Edge:
    id: str
    u: str
    v: str
    color: str


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


class Board:
    def __init__(self, ground, edges):
        self.ground = ground
        self.edges = tuple(edges)
        self.full = (1 << len(self.edges)) - 1
        self.adj = defaultdict(list)
        self.by_id = {}
        self.values = {0: Fraction(0)}
        if not isinstance(ground, str) or not NAME.fullmatch(ground):
            raise ValueError('invalid ground identifier')
        if len(edges) > LIMIT:
            raise ValueError(f'board exceeds {LIMIT} edges')
        for i, e in enumerate(edges):
            if any(not isinstance(s, str) or not NAME.fullmatch(s) for s in (e.id, e.u, e.v)):
                raise ValueError('invalid edge or vertex identifier')
            if e.id in self.by_id or e.color not in ('B', 'R'):
                raise ValueError('duplicate edge id or invalid color')
            self.by_id[e.id] = i
            self.adj[e.u].append(i)
            if e.v != e.u:
                self.adj[e.v].append(i)
        if self.supported(self.full) != self.full:
            raise ValueError('input contains an ungrounded edge')
        for component in self.components(self.full):
            if component.bit_count() > GENERAL_LIMIT and self.path(component) is None:
                raise ValueError(f'non-stalk component exceeds {GENERAL_LIMIT} edges')

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict) or data.get('format') != 'grove/1':
            raise ValueError('expected a grove/1 board')
        edges = data.get('edges')
        if not isinstance(edges, list) or len(edges) > LIMIT:
            raise ValueError('invalid edge list or too many edges')
        parsed = []
        for obj in edges:
            if not isinstance(obj, dict) or set(obj) != {'id', 'u', 'v', 'color'}:
                raise ValueError('each edge needs id, u, v and color')
            parsed.append(Edge(**obj))
        return cls(data.get('ground'), parsed)

    def dump(self):
        return {'format': 'grove/1', 'ground': self.ground, 'edges': [asdict(e) for e in self.edges]}

    def supported(self, mask):
        seen = {self.ground}
        stack = [self.ground]
        keep = 0
        while stack:
            vertex = stack.pop()
            for i in self.adj[vertex]:
                bit = 1 << i
                if not mask & bit or keep & bit:
                    continue
                keep |= bit
                edge = self.edges[i]
                other = edge.v if vertex == edge.u else edge.u
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        return keep

    def components(self, mask):
        # Ground can be shared without coupling plays. Never expand through it.
        while mask:
            first = next(bits(mask))
            stack = [first]
            component = 0
            while stack:
                i = stack.pop()
                bit = 1 << i
                if not mask & bit:
                    continue
                mask ^= bit
                component |= bit
                e = self.edges[i]
                for v in (e.u, e.v):
                    if v != self.ground:
                        stack.extend(self.adj[v])
            yield component

    def path(self, component):
        vertex = self.ground
        remaining = component
        path = []
        seen = {vertex}
        while remaining:
            choices = [i for i in self.adj[vertex] if remaining & (1 << i)]
            if len(choices) != 1:
                return None
            i = choices[0]
            e = self.edges[i]
            vertex = e.v if vertex == e.u else e.u
            if vertex in seen:
                return None
            seen.add(vertex)
            path.append(i)
            remaining ^= 1 << i
        return path

    def cut(self, mask, i):
        return self.supported(mask & ~(1 << i))

    def value(self, mask):
        if mask in self.values:
            return self.values[mask]
        parts = list(self.components(mask))
        if len(parts) > 1:
            value = sum((self.value(p) for p in parts), Fraction())
        else:
            path = self.path(mask)
            if path is not None:
                value = stalk_value(''.join(self.edges[i].color for i in path))
            else:
                choices = {'B': [], 'R': []}
                for i in bits(mask):
                    choices[self.edges[i].color].append(self.value(self.cut(mask, i)))
                value = simplest(max(choices['B'], default=None), min(choices['R'], default=None))
        self.values[mask] = value
        return value


def plant(word, prefix='s'):
    previous = 'ground'
    edges = []
    for n, color in enumerate(word, start=1):
        node = f'{prefix}{n}'
        edges.append(Edge(node, previous, node, color))
        previous = node
    return Board('ground', edges)


def compose(boards):
    edges = []
    for ix, board in enumerate(boards, start=1):
        # Relabel even repeated compositions to keep identifiers bounded.
        vertices = {board.ground: 'ground'}
        for n, e in enumerate(board.edges, start=1):
            for v in (e.u, e.v):
                if v not in vertices:
                    vertices[v] = f'c{ix}v{len(vertices)}'
            edges.append(Edge(f'c{ix}e{n}', vertices[e.u], vertices[e.v], e.color))
    return Board('ground', edges)


def balance(base, target):
    a, b = base.value(base.full), target.value(target.full)
    word = make_word(b - a)
    result = compose((base, plant(word)))
    actual = result.value(result.full)
    if actual != b:
        raise ArithmeticError('failed balance certificate')
    return result, {'base': str(a), 'target': str(b), 'correction': str(b - a),
                    'ground_up': word, 'verified_result': str(actual)}
