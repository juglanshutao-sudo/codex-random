"""Fixed-order, non-preemptive description scheduling on millisecond intervals."""
from bisect import bisect_right
from dataclasses import dataclass


@dataclass(frozen=True)
class Line:
    id: str
    text: str
    start: int
    end: int
    duration: int
    weight: int


@dataclass(frozen=True)
class Take:
    line: int
    start: int
    end: int


@dataclass(frozen=True)
class Node:
    take: Take
    prev: 'Node | None'


@dataclass(frozen=True)
class State:
    finish: int
    weight: int
    count: int
    tail: Node | None

    @property
    def score(self):
        return self.weight, self.count


def free_gaps(duration, occupied):
    gaps = []
    cursor = 0
    for start, end in sorted(occupied):
        if cursor < start:
            gaps.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < duration:
        gaps.append((cursor, duration))
    return gaps


def place(line, finish, gaps, gap_ends):
    lower = max(line.start, finish)
    for i in range(bisect_right(gap_ends, lower), len(gaps)):
        start, end = gaps[i]
        candidate = max(start, lower)
        if candidate + line.duration > line.end:
            break
        if candidate + line.duration <= end:
            return candidate
    return None


def schedule(lines, gaps, required=()):
    """Keep increasing score records in finish order. Old states win exact ties."""
    required = set(required)
    unknown = required.difference(line.id for line in lines)
    if unknown:
        raise ValueError('未知必录条目：' + ', '.join(sorted(unknown)))
    gap_ends = [end for _, end in gaps]
    frontier = [State(0, 0, 0, None)]
    widest = 1
    for i, line in enumerate(lines):
        # At a mandatory line, dropping the line is not a legal transition.
        by_finish = {} if line.id in required else {state.finish: state for state in frontier}
        for state in frontier:
            start = place(line, state.finish, gaps, gap_ends)
            if start is None:
                continue
            end = start + line.duration
            score = state.weight + line.weight, state.count + 1
            if end not in by_finish or score > by_finish[end].score:
                by_finish[end] = State(end, *score, Node(Take(i, start, end), state.tail))
        if not by_finish:
            raise ValueError(f'必录条目 {line.id} 与保护区、窗口或先前必录条目的次序冲突')
        frontier = []
        for end in sorted(by_finish):
            state = by_finish[end]
            if not frontier or state.score > frontier[-1].score:
                frontier.append(state)
        widest = max(widest, len(frontier))
    winner = frontier[-1]
    takes = []
    node = winner.tail
    while node is not None:
        takes.append(node.take)
        node = node.prev
    return takes[::-1], (winner.weight, winner.count, winner.finish), widest
