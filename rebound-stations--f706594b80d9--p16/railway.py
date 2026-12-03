"""Rules, portable scores and a deterministic two-ply player."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json

FACES = ("12", "21", "23", "32", "31", "13")
SOUTH, NORTH = "south", "north"
OTHER = {SOUTH: NORTH, NORTH: SOUTH}
HOME = Path(__file__).resolve().parent

@dataclass(frozen=True)
class State:
    n: int
    tiles: tuple
    side: str

@dataclass(frozen=True)
class Run:
    path: tuple
    relays: tuple


def label(n, cell):
    if cell == n*n:
        return "N"
    if cell == n*n+1:
        return "S"
    return chr(65 + cell % n) + str(1 + cell // n)


def locate(n, name):
    if not isinstance(name, str):
        raise ValueError("Station names must be strings")
    choices = {label(n, i): i for i in range(n*n+2)}
    if name not in choices:
        raise ValueError(f"Unknown station {name!r}")
    return choices[name]


def setup(data):
    if not isinstance(data, dict):
        raise ValueError("Opening must be an object")
    n, side, items = data.get("size"), data.get("turn"), data.get("stations")
    if type(n) != int or n not in (3, 5) or side not in (SOUTH, NORTH):
        raise ValueError("Choose size 3 or 5 and turn south or north")
    if not isinstance(items, dict) or len(items) > 6:
        raise ValueError("Use a station map with up to six signs")
    tiles = [""] * (n*n + 2)
    for name, face in items.items():
        i = locate(n, name)
        if i >= n*n or face not in FACES:
            raise ValueError("Signs belong on the grid with a valid front/back pair")
        tiles[i] = face
    return State(n, tuple(tiles), side)


def goal(s):
    return s.n*s.n + (s.side == NORTH)


@lru_cache(maxsize=4)
def network(n):
    grid = [[] for _ in range(n*n+2)]
    for r in range(n):
        for c in range(n):
            i = r*n+c
            for dr, dc in ((-1,0),(0,-1),(0,1),(1,0)):
                if 0 <= r+dr < n and 0 <= c+dc < n:
                    grid[i].append((r+dr)*n+c+dc)
    for i, gate in ((n//2,n*n), (n*(n-1)+n//2,n*n+1)):
        grid[i].append(gate)
        grid[gate].append(i)
    return grid


@lru_cache(maxsize=192)
def runs(s):
    """Enumerate full physical paths, preserving distinct traversals."""
    if any(s.tiles[-2:]):
        return ()
    n = s.n
    rows = range(n-1,-1,-1) if s.side == SOUTH else range(n)
    grid = network(n)
    starts = []
    for row in rows:
        starts = [i for i in range(row*n,(row+1)*n) if s.tiles[i]]
        if starts:
            break
    found = []
    for start in starts:
        path, relays, tracks = [start], [], set()

        def travel(current, remaining):
            for nxt in grid[current]:
                edge = (min(current,nxt), max(current,nxt))
                if edge in tracks or (nxt >= n*n and (nxt != goal(s) or remaining != 1)):
                    continue
                tile = s.tiles[nxt] if nxt != start else ""
                if tile and (remaining != 1 or nxt in relays):
                    continue
                tracks.add(edge)
                path.append(nxt)
                if remaining > 1:
                    travel(nxt, remaining-1)
                elif tile:
                    relays.append(nxt)
                    travel(nxt, int(tile[0]))
                    relays.pop()
                else:
                    found.append(Run(tuple(path), tuple(relays)))
                path.pop()
                tracks.remove(edge)

        travel(start, int(s.tiles[start][0]))
    return tuple(found)


def arrive(s, run):
    tiles = list(s.tiles)
    start, dest = run.path[0], run.path[-1]
    token = tiles[start]
    tiles[start] = ""
    tiles[dest] = token
    for relay in run.relays:
        tiles[relay] = s.tiles[relay][::-1]
    return State(s.n, tuple(tiles), OTHER[s.side])


def outcome(state, seen):
    previous = OTHER[state.side]
    if any(state.tiles[-2:]):
        return previous + "-arrival"
    if not runs(state):
        return previous + "-blockade"
    if seen[state] >= 3:
        return "draw-repetition"
    return ""


class Match:
    def __init__(self, opening):
        self.initial = setup(opening)
        self.state = self.initial
        self.positions = [self.initial]
        self.record = []
        self.seen = Counter([self.state])
        self.result = outcome(self.state,self.seen)

    def play(self, path):
        if self.result:
            raise ValueError("The game has already ended")
        if not isinstance(path,(list,tuple)) or not 2 <= len(path) <= 20:
            raise ValueError("A route needs 2–20 named stops, including its origin")
        cells = tuple(locate(self.state.n, name) for name in path)
        chosen = next((r for r in runs(self.state) if r.path == cells), None)
        if chosen is None:
            raise ValueError("Illegal route for the current position")
        self.state = arrive(self.state,chosen)
        self.record.append(chosen)
        self.positions.append(self.state)
        self.seen[self.state] += 1
        self.result = outcome(self.state,self.seen)


def read_score(data):
    if not isinstance(data, dict) or data.get("format") != "rebound/1":
        raise ValueError("Expected a rebound/1 score")
    history = data.get("moves")
    if not isinstance(history,list):
        raise ValueError("Moves must be a list of complete routes")
    match = Match(data.get("opening"))
    for i, path in enumerate(history,1):
        try:
            match.play(path)
        except ValueError as exc:
            raise ValueError(f"Move {i}: {exc}") from exc
    return match


def named(n, path):
    return [label(n,i) for i in path]


def options(s):
    """Equivalent post-states share a representative in the search only."""
    distinct = {}
    for run in runs(s):
        after = arrive(s,run)
        old = distinct.get(after)
        if old is None or (len(run.path),run.path) < (len(old.path),old.path):
            distinct[after] = run
    return distinct


def computer(match):
    """Perfect one-reply terminal check, then compare worst reply's geometry."""
    s = match.state
    if match.result:
        raise ValueError("The game has already ended")
    best, chosen = None, None
    for after, run in options(s).items():
        if after.tiles[goal(s)] or not runs(after):
            return run
        if match.seen[after] >= 2:
            score = 0
        else:
            # All replies are examined; the evaluator rewards options on our next line.
            worst = []
            for reply, counter in options(after).items():
                if reply.tiles[goal(after)] or not runs(reply):
                    worst.append(-10000)
                    break
                if match.seen[reply] >= 2:
                    worst.append(0)
                    continue
                my_runs = runs(reply)
                if any(r.path[-1] == goal(reply) for r in my_runs):
                    worst.append(5000)
                else:
                    # Distinct destinations control space. Progress uses our orientation.
                    targets = {r.path[-1] for r in my_runs}
                    rows = [i//s.n for i in targets]
                    progress = s.n-1-min(rows) if s.side == SOUTH else max(rows)
                    worst.append(3*progress + len(targets) - 8)
            score = min(worst)
        rank = (score,-len(run.path),tuple(-i for i in run.path))
        if best is None or rank > best:
            best, chosen = rank, run
    return chosen


def load_file(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)
