"""Exact final-score analysis of Kalah positions with at most eight live seeds."""
from functools import lru_cache
from typing import NamedTuple

from kalah import END, NORTH, SOUTH, NAMES, legal, sow

MAX_LIVE = 8


class Line(NamedTuple):
    pit: int
    scores: tuple[int, int]
    moves: tuple[tuple[int, int], ...]


class Endgame(NamedTuple):
    lines: tuple[Line, ...]
    positions: int


def analyze(state):
    live = sum(state.board[:6]) + sum(state.board[7:13])
    if state.side == END:
        raise ValueError("The game has ended. Replay an earlier position to study a decision.")
    if live > MAX_LIVE:
        raise ValueError(f"{live} seeds remain in play. Exact analysis starts at {MAX_LIVE} or fewer.")

    @lru_cache(maxsize=None)
    def solve(node):
        if node.side == END:
            return node.board[6] - node.board[13], None
        # Pit numbers break ties deterministically. Every branch goes to a sweep.
        pick = max if node.side == SOUTH else min
        children = ((solve(sow(node, p).after)[0], p) for p in legal(node))
        return pick(children, key=lambda choice: choice[0])

    lines = []
    for pit in legal(state):
        moves = [(state.side, pit)]
        node = sow(state, pit).after
        while node.side != END:
            _, reply = solve(node)
            moves.append((node.side, reply))
            node = sow(node, reply).after
        solve(node)
        lines.append(Line(pit, (node.board[6], node.board[13]), tuple(moves)))
    # The total seed count is fixed, so maximizing one's store maximizes margin.
    lines.sort(key=lambda line: -line.scores[state.side])
    return Endgame(tuple(lines), solve.cache_info().currsize + 1)


def report(state):
    outcome = analyze(state)
    best = outcome.lines[0].scores[state.side]
    lines = [f"Exact endgame | {NAMES[state.side]} to sow",
             "Final scores assume best play by both sides."]
    for line in outcome.lines:
        s, n = line.scores
        marker = " *" if line.scores[state.side] == best else ""
        margin = line.scores[state.side] - line.scores[1 - state.side]
        forecast = "draw" if margin == 0 else f"{'win' if margin > 0 else 'loss'} by {abs(margin)}"
        lines.append(f"Pit {line.pit}{marker}: {forecast} | South {s}, North {n}")
        path = " ".join(f"{NAMES[actor][0]}{pit}" for actor, pit in line.moves)
        lines.append(f"  {path}")
    lines.append(f"* Best for {NAMES[state.side]}. S = South, N = North. {outcome.positions} distinct positions.")
    return "\n".join(lines)
