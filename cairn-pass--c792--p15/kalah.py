"""Cairn Pass rules and alpha-beta player. Pits are numbered 1..6 on each bank."""
from typing import NamedTuple

SOUTH, NORTH, END = 0, 1, -1
NAMES = ("South", "North")
STARTS = {"short": 3, "classic": 4, "deep": 6}
DEPTHS = {"scout": 2, "guide": 5, "expert": 8}


class Position(NamedTuple):
    board: tuple[int, ...]
    side: int


class Move(NamedTuple):
    after: Position
    pit: int
    last: int
    captured: int
    swept: tuple[int, int]


def initial(start="classic", first=SOUTH):
    bank = (STARTS[start],) * 6 + (0,)
    return Position(bank + bank, first)


def legal(state):
    if state.side == END:
        return ()
    offset = 7 * state.side
    return tuple(i + 1 for i in range(6) if state.board[offset + i])


def sow(state, pit):
    """Resolve a sow, capture, and terminal sweep before deciding the next mover."""
    if state.side == END or type(pit) is not int or not 1 <= pit <= 6:
        raise ValueError("Choose a playable pit from 1 to 6.")
    player = state.side
    start = player * 7
    store = start + 6
    rival_store = (1 - player) * 7 + 6
    last = start + pit - 1
    holes = list(state.board)
    seeds = holes[last]
    if not seeds:
        raise ValueError("That pit is empty.")
    holes[last] = 0
    for _ in range(seeds):
        last = (last + 1) % 14
        if last == rival_store:
            last = (last + 1) % 14
        holes[last] += 1

    captured = 0
    if start <= last < store and holes[last] == 1 and holes[12 - last]:
        captured = 1 + holes[12 - last]
        holes[last] = holes[12 - last] = 0
        holes[store] += captured

    next_side = player if last == store else 1 - player
    swept = (0, 0)
    if not any(holes[:6]) or not any(holes[7:13]):
        swept = sum(holes[:6]), sum(holes[7:13])
        holes[6] += swept[0]
        holes[13] += swept[1]
        holes[:6] = holes[7:13] = [0] * 6
        next_side = END
    return Move(Position(tuple(holes), next_side), pit, last, captured, swept)


def location(index):
    side, offset = divmod(index, 7)
    return NAMES[side] + (" store" if offset == 6 else f" {offset + 1}")


def describe(before, event):
    player = NAMES[before.side]
    after = event.after
    out = f"{player} {event.pit} lands in {location(event.last)}."
    if event.captured:
        opposite = location(12 - event.last)
        out += f" Captures {event.captured} ({event.captured - 1} from {opposite}, plus the landing seed)."
    if after.side == END:
        out += f" Final sweep: South +{event.swept[0]}, North +{event.swept[1]}."
    elif after.side == before.side:
        out += f" {player} plays again."
    return out


def evaluate(state):
    """Positive scores favour South; every terminal win outranks a heuristic."""
    holes = state.board
    margin = holes[6] - holes[13]
    if state.side == END:
        return (10000 if margin > 0 else -10000 if margin < 0 else 0) + 16 * margin
    def potential(bank):
        return sum(bank) + 3 * sum(n > 0 and n % 13 == 6-i for i, n in enumerate(bank))
    return 16 * margin + potential(holes[:6]) - potential(holes[7:13])


class Analysis(NamedTuple):
    pit: int
    value: int
    visited: int


def choose(state, depth=5):
    """Depth counts sows. Node roles follow the resulting side, even on a bonus turn."""
    if state.side == END or type(depth) is not int or depth < 1:
        raise ValueError("Search needs a live position and positive depth.")
    table = {}
    visited = 0
    inf = 1_000_000

    def search(node, remaining, alpha, beta):
        nonlocal visited
        visited += 1
        if remaining == 0 or node.side == END:
            return evaluate(node), 0
        key = (node, remaining)
        low, high = alpha, beta
        if key in table:
            value, kind, best = table[key]
            if kind == "exact":
                return value, best
            if kind == "lower":
                alpha = max(alpha, value)
            else:
                beta = min(beta, value)
            if alpha >= beta:
                return value, best

        maximizing = node.side == SOUTH
        options = [sow(node, pit) for pit in legal(node)]
        options.sort(key=lambda m: (m.after.side == node.side, m.captured,
                                    m.after.board[node.side * 7 + 6]), reverse=True)
        best_value = -inf if maximizing else inf
        best = options[0].pit
        for event in options:
            value, _ = search(event.after, remaining - 1, alpha, beta)
            if (value > best_value) if maximizing else (value < best_value):
                best_value, best = value, event.pit
            if maximizing:
                alpha = max(alpha, best_value)
            else:
                beta = min(beta, best_value)
            if alpha >= beta:
                break
        kind = "upper" if best_value <= low else "lower" if best_value >= high else "exact"
        table[key] = best_value, kind, best
        return best_value, best

    value, pit = search(state, depth, -inf, inf)
    return Analysis(pit, value, visited)
