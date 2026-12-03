"""Labeled treadle boards and sequenced two-foot movement on a rising-shed loom."""
from dataclasses import dataclass
from itertools import combinations, product
from collections import Counter


@dataclass(frozen=True)
class Loom:
    treadles: int
    pairs: tuple


def read_loom(data):
    if not isinstance(data, dict) or set(data) != {'mechanism', 'treadles', 'allowed_pairs'}:
        raise ValueError("loom requires mechanism, treadles and allowed_pairs")
    t = data['treadles']
    if data['mechanism'] != 'rising_union' or type(t) != int or not 1 <= t <= 12:
        raise ValueError("expected rising_union with 1..12 treadles")
    pairs = data['allowed_pairs']
    if pairs == 'all':
        return Loom(t, tuple(combinations(range(1, t + 1), 2)))
    if not isinstance(pairs, list):
        raise ValueError("allowed_pairs must be a list or all")
    for pair in pairs:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(x) != int for x in pair) or not 1 <= pair[0] < pair[1] <= t):
            raise ValueError("pair must list two in-range treadles from left to right")
    return Loom(t, tuple(sorted(set(map(tuple, pairs)))))


def foot_plan(board, picks, loom, cyclic=False):
    """For one board, minimize double presses, then travel in the chosen boundary model."""
    t = loom.treadles
    positions = list(combinations(range(1, t + 1), 2)) if t > 1 else [(1, 0)]
    actions = {}
    for target in set(picks):
        singles = {j for j, tied in enumerate(board, 1) if tied == target}
        choices = {}
        if target == 0:
            choices = {pos: () for pos in positions}
        elif singles:
            for pos in positions:
                for pedal in pos:
                    if pedal in singles:
                        choices[pos] = (pedal,)
                        break
        else:
            choices = {pair: pair for pair in loom.pairs if board[pair[0]-1] | board[pair[1]-1] == target}
        if not choices:
            return None
        actions[target] = choices

    layers = [actions[target] for target in picks]
    doubles = sum(len(next(iter(layer.values()))) == 2 for layer in layers)
    if not cyclic:
        travel, steps = shortest_route(layers, (1, t if t > 1 else 0))
        return (doubles, travel), steps

    # Cut the cycle at the pick with the fewest distinct postures. Each closed
    # route occurs under one of these anchors; the cut is undone before export.
    cut = min(range(len(picks)), key=lambda i: len(layers[i]))
    remaining = layers[cut+1:] + layers[:cut]
    best = None
    for position, pressed in layers[cut].items():
        travel, tail = shortest_route(remaining, position, close=True)
        if best is None or travel < best[0]:
            rotated = ((*position, pressed),) + tail
            original_order = rotated[-cut:] + rotated[:-cut] if cut else rotated
            best = travel, original_order
        if travel == 0:
            break
    return (doubles, best[0]), best[1]


def travel_between(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])


def shortest_route(layers, start, close=False):
    costs = {start: 0}
    parents = []
    for choices in layers:
        previous, updated = {}, {}
        for pos in choices:
            cost, origin = min((v + travel_between(pos, old), old) for old,v in costs.items())
            updated[pos] = cost
            previous[pos] = origin
        costs = updated
        parents.append(previous)
    distance, end = min((v + (travel_between(pos, start) if close else 0), pos)
                        for pos,v in costs.items())
    steps = []
    for layer, prev in zip(reversed(layers), reversed(parents)):
        steps.append((*end, layer[end]))
        end = prev[end]
    return distance, tuple(reversed(steps))


def seed_boards(targets, loom, n):
    """Try removing redundant columns; physical positions are evaluated by foot_plan."""
    t = loom.treadles
    nonzero = list(dict.fromkeys(v for v in targets if v))
    if len(nonzero) <= t:
        yield tuple(nonzero + [0] * (t-len(nonzero)))
    used = sum(1 << i for i in range(n) if any(m & (1 << i) for m in nonzero))
    if len(nonzero) > t + len(loom.pairs):
        return
    # Seed synthesis is bounded separately from the exact board budget.
    if len(nonzero) > 24:
        return
    for extra in [0] + [1 << i for i in range(n) if used & (1 << i)]:
        basis = list(dict.fromkeys(nonzero + ([extra] if extra else [])))
        for x in sorted(basis, key=int.bit_count, reverse=True):
            rest = [a for a in basis if a != x]
            possible = set(rest) | {a | b for a,b in combinations(rest, 2)}
            if set(nonzero) <= possible:
                basis = rest
        if len(basis) <= t:
            a = basis + [0] * (t-len(basis))
            yield tuple(a)
            yield tuple(reversed(a))


def run(draft, loom, budget, cyclic=False):
    picks, t = draft.picks, loom.treadles
    frequencies = Counter(picks)
    targets = set(frequencies) - {0}
    # Each useful tie-up column is contained in at least one requested shed.
    domain = [m for m in range(1 << draft.shafts) if not m or any(m & v == m for v in targets)]
    domain.sort(key=lambda m: (-frequencies[m], -m.bit_count(), m))
    size = len(domain)**t
    stats = dict(domain_size=len(domain), labeled_boards=size, exact_boards=0, seed_boards=0,
                 exact_budget=budget, distinct_nonempty_sheds=len(targets), action_capacity=t+len(loom.pairs))
    best = None
    if len(targets) > t + len(loom.pairs):
        return 'infeasible', None, {**stats, 'reason':'more distinct sheds than legal nonempty actions'}

    def consider(board):
        nonlocal best
        coverage = set(board) | {0}
        if targets - coverage:
            coverage.update(board[a-1] | board[b-1] for a,b in loom.pairs)
        if not targets <= coverage:
            return
        min_doubles = sum(frequencies[v] for v in targets - set(board))
        if best and min_doubles > best[0][0]:
            return
        result = foot_plan(board, picks, loom, cyclic)
        if result:
            score, steps = result
            if best is None or score < best[0]:
                best = score, board, steps

    for board in dict.fromkeys(seed_boards(picks, loom, draft.shafts)):
        stats['seed_boards'] += 1
        consider(board)
    for board in product(domain, repeat=t):
        if best and best[0] == (0, 0):
            return 'optimal', best, {**stats, 'reason':'attains nonnegative objective lower bound'}
        if stats['exact_boards'] == budget:
            return ('feasible' if best else 'unknown'), best, {**stats, 'reason':'board budget exhausted'}
        stats['exact_boards'] += 1
        consider(board)
    return ('optimal' if best else 'infeasible'), best, {**stats, 'reason':'exhausted labeled board domain'}
