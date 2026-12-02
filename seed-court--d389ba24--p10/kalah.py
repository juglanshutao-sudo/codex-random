"""Seed Court. Board order follows sowing. Seats 0 and 1 own seven slots each."""
from dataclasses import dataclass
from math import inf


@dataclass(frozen=True)
class Position:
    board: tuple[int, ...]
    seat: int = 0

    @classmethod
    def opening(cls, seeds=4):
        if type(seeds) is not int or not 1 <= seeds <= 6:
            raise ValueError("初始种数须为 1–6 的整数")
        return cls(tuple(([seeds] * 6 + [0]) * 2))

    def legal(self):
        return [p for p in range(1, 7) if self.board[7 * self.seat + p - 1]]

    @property
    def done(self):
        return not any(self.board[:6]) or not any(self.board[7:13])


@dataclass(frozen=True)
class Step:
    position: Position
    hand: int
    last: int
    captured: int
    bonus: bool
    sweep: tuple[int, int]


def sow(pos, pit):
    if pos.done or type(pit) is not int or pit not in pos.legal():
        raise ValueError(f"当前局面不能播第 {pit} 坑")
    b = list(pos.board)
    seat = pos.seat
    store = 7 * seat + 6
    skip = 19 - store
    i = 7 * seat + pit - 1
    hand = b[i]
    b[i] = 0
    for _ in range(hand):
        i = (i + 1) % 14
        if i == skip:
            i = (i + 1) % 14
        b[i] += 1
    capture = 0
    if store - 6 <= i < store and b[i] == 1 and b[12 - i]:
        capture = b[12 - i] + 1
        b[store] += capture
        b[12 - i] = b[i] = 0
    sweep = (0, 0)
    done = not any(b[:6]) or not any(b[7:13])
    if done:
        sweep = (sum(b[:6]), sum(b[7:13]))
        for start, gain in zip((0, 7), sweep):
            b[start:start + 6] = [0] * 6
            b[start + 6] += gain
    bonus = i == store and not done
    return Step(Position(tuple(b), seat if bonus else 1 - seat), hand, i,
                capture, bonus, sweep)


def evaluate(pos):
    """South-oriented estimate, in eighths of a seed. Terminal scores are exact."""
    b = pos.board
    return 8 * (b[6] - b[13]) + (sum(b[:6]) - sum(b[7:13]))


@dataclass(frozen=True)
class Line:
    pit: int
    score: int
    variation: tuple[int, ...]


def analyses(pos, depth):
    """Search both branches of a bonus turn from the actual mover's perspective."""
    nodes = 0
    def visit(state, remaining, alpha, beta):
        nonlocal nodes
        nodes += 1
        if remaining == 0 or state.done:
            return evaluate(state), ()
        sign = 1 if state.seat == 0 else -1
        best, path = -sign * inf, ()
        moves = [(pit, sow(state, pit)) for pit in state.legal()]
        moves.sort(key=lambda pair: (pair[1].bonus, pair[1].captured), reverse=True)
        for pit, step in moves:
            score, rest = visit(step.position, remaining - 1, alpha, beta)
            if sign * score > sign * best:
                best, path = score, (pit,) + rest
            if sign == 1:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            if alpha >= beta:
                break
        return best, path

    if not 1 <= depth <= 8:
        raise ValueError("搜索深度须为 1–8")
    lines = []
    for pit in pos.legal():
        score, tail = visit(sow(pos, pit).position, depth - 1, -inf, inf)
        lines.append(Line(pit, score if pos.seat == 0 else -score, (pit,) + tail))
    lines.sort(key=lambda item: (-item.score, item.pit))
    return lines, nodes
