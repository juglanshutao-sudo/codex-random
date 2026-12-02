"""Acoustic field and simultaneous one-beat ecology. Coordinates are (row, col)."""
from collections import deque
from dataclasses import dataclass
from typing import NamedTuple

STEPS = ((-1, 0), (0, 1), (1, 0), (0, -1))  # north, east, south, west


def coordinate(tile):
    r, c = tile
    return f"{chr(65 + r)}{c+1}"


class State(NamedTuple):
    moth: tuple
    newt: tuple
    echo: str
    strikes: int
    beats: int


@dataclass(frozen=True)
class Intent:
    start: tuple
    wish: tuple
    reason: str


@dataclass(frozen=True)
class Tick:
    state: State
    moth: Intent
    newt: Intent
    conflict: str
    source: str
    reach: int


class Room:
    def __init__(self, data):
        self.id, self.name = data["id"], data["name"]
        self.note, self.bloom = data["note"], data["bloom"]
        self.map = data["map"]
        cells = {(r, c): ch for r, row in enumerate(self.map) for c, ch in enumerate(row) if ch != '#'}
        self.neighbors = {
            (r,c): tuple((r+dr, c+dc) for dr,dc in STEPS if (r+dr,c+dc) in cells)
            for r,c in cells
        }
        self.beacons = {v:k for k,v in cells.items() if v.isdigit()}
        self.ranges = dict(zip(sorted(self.beacons), data["range"], strict=True))
        self.goals = tuple(tuple(x) for x in data["goals"])
        self.initial = State(*map(tuple, data["start"]), "", data["strikes"], data["beats"])
        self.fields = {}
        for name, source in self.beacons.items():
            dist = {source:0}
            todo = deque([source])
            while todo:
                tile = todo.popleft()
                for n in self.neighbors[tile]:
                    if n not in dist:
                        dist[n] = dist[tile] + 1
                        todo.append(n)
            assert len(dist) == len(cells), self.name
            self.fields[name] = dist
        assert len(set(self.goals)) == 2 and len(set(self.initial[:2])) == 2
        assert all(x in cells for x in (*self.goals, *self.initial[:2]))

    def status(self, s):
        if s[:2] == self.goals:
            return 'restored'
        if not s.beats or (not s.strikes and not s.echo):
            return 'quiet'
        return 'open'

    def actions(self, s):
        if self.status(s) != 'open':
            return ()
        return (*sorted(self.beacons), 'wait') if s.strikes else ('wait',)


def sense(room, tile, beacon, reach, seek):
    if not beacon:
        return Intent(tile, tile, 'silence')
    field = room.fields[beacon]
    here = field[tile]
    if here > reach:
        return Intent(tile, tile, f'out of range ({here}>{reach})')
    neighbors = room.neighbors[tile]
    best = (min if seek else max)([here] + [field[n] for n in neighbors])
    if best == here:
        return Intent(tile, tile, 'at source' if seek else 'sheltered')
    choices = [n for n in neighbors if field[n] == best]
    reason = f'distance {here}->{best}'
    if len(choices) > 1:
        reason += ', compass tie'
    return Intent(tile, choices[0], reason)


def resolve(intents):
    """Names, not iteration order, identify starting tiles and wishes."""
    a, b = intents['moth'], intents['newt']
    if a.wish == b.wish:
        return (a.start, b.start), 'same tile'
    if (a.wish, b.wish) == (b.start, a.start):
        return (a.start, b.start), 'crossing'
    return (a.wish, b.wish), ''


def tick(room, s, action):
    if action not in room.actions(s):
        raise ValueError('unavailable action')
    wait = action == 'wait'
    source = s.echo if wait else action
    reach = max(0, room.ranges[source] - int(wait)) if source else 0
    moth = sense(room, s.moth, source, reach, True)
    newt = sense(room, s.newt, source, reach, False)
    positions, conflict = resolve({'moth': moth, 'newt': newt})
    after = State(*positions, '' if wait else action, s.strikes - int(not wait), s.beats-1)
    return Tick(after, moth, newt, conflict, source, reach)


def solve(room, start):
    """Minimum beats from the current state; FIFO with full-state keys."""
    todo, parents = deque([start]), {start: None}
    while todo:
        s = todo.popleft()
        if room.status(s) == 'restored':
            tape = []
            while parents[s] is not None:
                s, move = parents[s]
                tape.append(move)
            return list(reversed(tape))
        for action in room.actions(s):
            child = tick(room, s, action).state
            if child not in parents:
                parents[child] = (s, action)
                todo.append(child)
    return None
