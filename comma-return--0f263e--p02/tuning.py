"""Minimax five-limit triad tuning with root budgets and exact ties."""
from dataclasses import dataclass
import math
import re

NAMES = 'C Db D Eb E F F# G Ab A Bb B'.split()
NATURALS = dict(zip('CDEFGAB', (0, 2, 4, 5, 7, 9, 11)))
PAIRS = ((0, 1), (0, 2), (1, 2))


@dataclass(frozen=True)
class Chord:
    root: int
    minor: bool

    @property
    def name(self):
        return NAMES[self.root] + ('m' if self.minor else '')

    @property
    def pcs(self):
        return tuple((self.root + interval) % 12 for interval in self.intervals)

    @property
    def intervals(self):
        return (0, 3 if self.minor else 4, 7)

    @property
    def ideal(self):
        ratios = (1, 6/5 if self.minor else 5/4, 3/2)
        return tuple(1200 * math.log2(r) - 100 * n
                     for r, n in zip(ratios, self.intervals))


def parse_score(tokens):
    if not isinstance(tokens, list) or not tokens:
        raise ValueError('score must be a nonempty JSON list of chord names')
    chords = []
    for token in tokens:
        match = isinstance(token, str) and re.fullmatch(r'([A-G])([#b]?)(m?)', token)
        if not match:
            raise ValueError(f'invalid chord {token!r}; use C, F#m or Bb')
        note, accidental, minor = match.groups()
        root = (NATURALS[note] + {'#': 1, 'b': -1, '': 0}[accidental]) % 12
        chords.append(Chord(root, bool(minor)))
    if chords[0] != chords[-1]:
        raise ValueError('first and last chord must match')
    return chords


@dataclass(frozen=True)
class Edge:
    u: int
    v: int
    base: float
    stretch: int
    reason: str


def constraint_graph(chords, budget, mode, anchor_index=0):
    if not 0 <= anchor_index < len(chords):
        raise ValueError('anchor event must be within the score')
    if not math.isfinite(budget) or budget < 0:
        raise ValueError('root budget must be finite and nonnegative')
    if mode not in ('fixed', 'adaptive'):
        raise ValueError('unknown tuning mode')
    parent = list(range(3 * len(chords)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    occurrences = [{pc: 3*t+i for i, pc in enumerate(c.pcs)} for t, c in enumerate(chords)]
    if mode == 'adaptive':
        for t, curr in enumerate(occurrences):
            prev = occurrences[t-1]  # Includes the mandatory end-to-start join.
            for pc in curr.keys() & prev.keys():
                parent[find(curr[pc])] = find(prev[pc])
    else:
        first = {}
        for curr in occurrences:
            for pc, i in curr.items():
                parent[find(i)] = find(first.setdefault(pc, i))
    # Dense integer coordinates, numbered by first occurrence in the score.
    dense = {}
    ids = [dense.setdefault(find(i), len(dense)) for i in range(len(parent))]
    nodes = [ids[t:t+3] for t in range(0, len(ids), 3)]
    anchor = nodes[anchor_index][0]
    edges = []
    for t, (c, row) in enumerate(zip(chords, nodes)):
        edges.extend((Edge(anchor, row[0], budget, 0, f'{t+1}:{c.name} root upper'),
                      Edge(row[0], anchor, budget, 0, f'{t+1}:{c.name} root lower')))
        ideal = c.ideal
        for a, b in PAIRS:
            target = ideal[b] - ideal[a]
            label = f'{t+1}:{c.name} {NAMES[c.pcs[a]]}-{NAMES[c.pcs[b]]}'
            edges.extend((Edge(row[a], row[b], target, 1, label+' upper'),
                          Edge(row[b], row[a], -target, 1, label+' lower')))
    return nodes, edges, len(dense)


def feasibility(size, edges, error):
    """Bellman–Ford from implicit zero-weight source to all variables."""
    dist = [0.] * size
    parent_edge = [-1] * size
    weights = [edge.base + error * edge.stretch for edge in edges]
    for _ in range(size):
        last = None
        for i, edge in enumerate(edges):
            limit = dist[edge.u] + weights[i]
            if dist[edge.v] > limit + 1e-12:
                dist[edge.v] = limit
                parent_edge[edge.v] = i
                last = edge.v
        if last is None:
            return dist, []
    for _ in range(size):
        last = edges[parent_edge[last]].u
    cycle, current = [], last
    while True:
        i = parent_edge[current]
        cycle.append(edges[i])
        current = edges[i].u
        if current == last:
            return None, list(reversed(cycle))


def measure(chords, offsets):
    errors, jumps = [], []
    for t, (c, row) in enumerate(zip(chords, offsets)):
        ideal = c.ideal
        errors.extend(abs((row[b]-row[a])-(ideal[b]-ideal[a])) for a, b in PAIRS)
        if t:
            previous = dict(zip(chords[t-1].pcs, offsets[t-1]))
            jumps.extend(abs(x-previous[p]) for p, x in zip(c.pcs, row) if p in previous)
    return dict(worst_cents=max(errors), rms_cents=math.sqrt(sum(x*x for x in errors)/len(errors)),
                max_root_cents=max(abs(row[0]) for row in offsets),
                max_common_jump_cents=max(jumps, default=0.),
                max_return_cents=max(abs(a-b) for a, b in zip(offsets[0], offsets[-1])))


def solve(chords, budget, mode, anchor_index=0):
    nodes, edges, size = constraint_graph(chords, budget, mode, anchor_index)
    zero_solution, _ = feasibility(size, edges, 0.)
    if zero_solution is None:
        low, high = 0., 16.  # Equal temperament bounds all three deviations by 16 cents.
        while high-low > 1e-7:
            mid = (low+high)/2
            if feasibility(size, edges, mid)[0] is None:
                low = mid
            else:
                high = mid
        dist, _ = feasibility(size, edges, high)
        # The strictly infeasible side supplies a cycle with E >= -sum(base)/sum(stretch).
        _, cycle = feasibility(size, edges, max(0., low-1e-7))
        lower = -sum(e.base for e in cycle) / sum(e.stretch for e in cycle)
    else:
        dist, lower, cycle = zero_solution, 0., []
    origin = dist[nodes[anchor_index][0]]
    offsets = [[dist[i]-origin for i in row] for row in nodes]
    metrics = measure(chords, offsets)
    return dict(mode=mode, root_budget_cents=budget, metrics=metrics,
                lower_bound_cents=lower, optimality_gap_cents=metrics['worst_cents']-lower,
                note_table=[dict(chord=c.name, notes=[dict(pc=NAMES[p], node=i, offset_cents=x)
                                for p, i, x in zip(c.pcs, row, xs)])
                            for c, row, xs in zip(chords, nodes, offsets)],
                lower_bound_cycle=[vars(e) for e in cycle])
