"""按边可达性和 Conway simplicity rule 求有限红蓝 Hackenbush 的精确值。"""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import ceil, floor

MAX_EDGES = 18
DEFAULT_BUDGET = 32768
COLORS = ('B', 'R')

def bits(mask):
    while mask:
        digit = mask & -mask
        yield digit.bit_length() - 1
        mask ^= digit


def simplest(left, right):
    """空端点代表相应无穷。优先 0，再选最粗的二进格点。"""
    if left is not None and right is not None and left >= right:
        raise ValueError('选项开区间为空')
    if (left is None or left < 0) and (right is None or right > 0):
        return Fraction(0)
    if left is None or left < 0:
        return -simplest(-right, None if left is None else -left)
    scale = 1
    while True:
        candidate = Fraction(floor(left * scale) + 1, scale)
        if right is None or candidate < right:
            return candidate
        scale *= 2


@dataclass(frozen=True)
class Edge:
    id: str
    u: str
    v: str
    color: str


class Board:
    def __init__(self, spec):
        if not isinstance(spec, dict):
            raise ValueError('输入须为一个 JSON 图对象')
        ground, rows = spec.get('ground'), spec.get('edges')
        if not isinstance(ground, list) or not ground or not all(isinstance(s, str) and s for s in ground):
            raise ValueError('ground 须为非空的节点名称列表')
        if not isinstance(rows, list) or len(rows) > MAX_EDGES:
            raise ValueError(f'edges 须为列表，至多 {MAX_EDGES} 条')
        self.ground = frozenset(ground)
        self.edges = []
        self.index = {}
        self.adjacency = defaultdict(list)
        for row in rows:
            keys = ('id', 'u', 'v', 'color')
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k] for k in keys):
                raise ValueError('每边需要非空字符串 id、u、v、color')
            edge = Edge(*(row[k] for k in keys))
            if edge.id in self.index or edge.color not in COLORS:
                raise ValueError(f'重复的边 ID 或颜色不属于 B/R：{edge.id!r}')
            i = len(self.edges)
            self.index[edge.id] = i
            self.edges.append(edge)
            for node in {edge.u, edge.v}:
                self.adjacency[node].append((i, edge.v if node == edge.u else edge.u))
        self.full = (1 << len(self.edges)) - 1
        self.initial = self.grounded(self.full)

    def grounded(self, mask):
        reached = set(self.ground)
        frontier = list(reached)
        live = 0
        while frontier:
            node = frontier.pop()
            for i, neighbor in self.adjacency[node]:
                bit = 1 << i
                if mask & bit:
                    live |= bit
                    if neighbor not in reached:
                        reached.add(neighbor)
                        frontier.append(neighbor)
        return live

    def ids(self, mask):
        return [self.edges[i].id for i in bits(mask)]

    def moves(self, mask):
        for i in bits(mask):
            after = self.grounded(mask ^ (1 << i))
            yield i, after


def outcome(value):
    return {
        'B_first': 'B' if value > 0 else 'R',
        'R_first': 'R' if value < 0 else 'B'
    }


class Solver:
    def __init__(self, board, budget=DEFAULT_BUDGET):
        if not isinstance(budget, int) or not 1 <= budget <= 2 ** MAX_EDGES:
            raise ValueError(f'状态限额须介于 1 和 {2 ** MAX_EDGES}')
        self.board = board
        self.budget = budget
        self.values = {}

    def value(self, mask):
        if mask in self.values:
            return self.values[mask]
        options = {'B': [], 'R': []}
        for i, after in self.board.moves(mask):
            options[self.board.edges[i].color].append(self.value(after))
        if len(self.values) >= self.budget:
            raise ValueError(f'已达到状态限额 {self.budget}，求值未完成')
        v = simplest(max(options['B'], default=None), min(options['R'], default=None))
        self.values[mask] = v
        return v

    def describe(self, mask):
        v = self.value(mask)
        rows = []
        for i, after in self.board.moves(mask):
            e = self.board.edges[i]
            rows.append(dict(cut=e.id, color=e.color, fallen=self.board.ids(mask ^ after ^ (1 << i)),
                             next=after, value=str(self.values[after])))
        bounds = {}
        for color, choose in zip(COLORS, (max, min)):
            side = [r for r in rows if r['color'] == color]
            bound = choose((Fraction(r['value']) for r in side), default=None)
            for row in side:
                row['optimal'] = Fraction(row['value']) == bound
            bounds[color] = None if bound is None else str(bound)
        return dict(mask=mask, live=self.board.ids(mask), value=str(v), bounds=bounds,
                    winner=outcome(v), moves=rows)
