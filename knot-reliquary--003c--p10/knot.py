"""Closed annular diagrams built from local port and boundary involutions."""
from collections import defaultdict, deque
from dataclasses import dataclass
from hashlib import sha256

# Rows run from the central aperture toward the rim. Columns run clockwise.
N, E, S, W = range(4)
PAIR = {"X": (S, W, N, E), "L": (E, N, W, S), "R": (W, S, E, N)}
BORDERS = {"scallop": (0, 0), "counter": (0, 1), "turned": (1, 1)}
FIELDS = ("rosette", "drift", "brocade")


def seeded_tiles(seed, rows, cols, field):
    """Hash independent locations so tile generation is stable across runtimes."""
    def choose(row, col):
        if field == "rosette":
            col %= cols // 2
        elif field == "brocade":
            col %= 4
        key = f"kr1/{seed}/{row}/{col}".encode()
        n = int.from_bytes(sha256(key).digest()[:4], "big") % 100
        return "X" if n < 48 else "L" if n < 74 else "R"
    return ["".join(choose(row, col) for col in range(cols)) for row in range(rows)]


def validate_tiles(tiles):
    if not isinstance(tiles, list) or not 1 <= len(tiles) <= 6:
        raise ValueError("tile field must contain 1–6 rows")
    if not all(isinstance(row, str) for row in tiles):
        raise ValueError("tile rows must be strings")
    cols = len(tiles[0])
    if not 6 <= cols <= 32 or cols % 2:
        raise ValueError("use an even number of sectors from 6 to 32")
    if any(len(row) != cols or any(ch not in PAIR for ch in row) for row in tiles):
        raise ValueError("each row must have the same width and contain only X, L, R")


@dataclass(frozen=True)
class Step:
    row: int
    col: int
    enter: int
    leave: int
    crossing: int = 0


def neighbor(row, col, port, rows, cols, border):
    if port == E:
        return row, (col + 1) % cols, W
    if port == W:
        return row, (col - 1) % cols, E
    if port == N and row < rows - 1:
        return row + 1, col, S
    if port == S and row > 0:
        return row - 1, col, N
    shift = BORDERS[border][port == N]
    return row, (col + (1 if (col - shift) % 2 == 0 else -1)) % cols, port


def trace(tiles, border):
    validate_tiles(tiles)
    if border not in BORDERS:
        raise ValueError("unknown border")
    rows, cols = len(tiles), len(tiles[0])
    crossings = [(r, c) for r in range(rows) for c in range(cols) if tiles[r][c] == "X"]
    numbers = {p: i + 1 for i, p in enumerate(crossings)}
    used = set()
    loops = []
    for r in range(rows):
        for c in range(cols):
            for p in range(4):
                start = (r, c, p)
                if start in used:
                    continue
                loop = []
                here = start
                while here not in used:
                    row, col, enter = here
                    leave = PAIR[tiles[row][col]][enter]
                    used.update([here, (row, col, leave)])
                    loop.append(Step(row, col, enter, leave, numbers.get((row, col), 0)))
                    here = neighbor(row, col, leave, rows, cols, border)
                if here != start:
                    raise ValueError("port pairing produced an open or branched strand")
                loops.append(loop)
    return loops, crossings


def solve(words):
    """One phase bit per component; the index of a visit supplies local parity."""
    occurrences = defaultdict(list)
    for loop, word in enumerate(words):
        if len(word) % 2:
            raise ValueError(f"strand {loop + 1} has odd cyclic crossing parity")
        for position, crossing in enumerate(word):
            occurrences[crossing].append((loop, position % 2))
    graph = defaultdict(list)
    for crossing, visits in occurrences.items():
        if len(visits) != 2:
            raise ValueError(f"crossing {crossing} needs two visits")
        (a, ai), (b, bi) = visits
        flip = 1 ^ ai ^ bi
        graph[a].append((b, flip))
        graph[b].append((a, flip))
    phase = {}
    for loop in range(len(words)):
        if loop in phase:
            continue
        phase[loop] = 1
        queue = deque([loop])
        while queue:
            node = queue.popleft()
            for other, flip in graph[node]:
                expect = phase[node] ^ flip
                if other not in phase:
                    phase[other] = expect
                    queue.append(other)
                elif phase[other] != expect:
                    raise ValueError("crossings impose incompatible alternating phases")
    return [[v if phase[i] ^ (j % 2) else -v for j, v in enumerate(word)] for i, word in enumerate(words)]


class Diagram:
    def __init__(self, tiles, border):
        self.tiles = tiles
        self.border = border
        self.rows = len(tiles)
        self.loops, self.crossings = trace(tiles, border)
        self.cols = len(tiles[0])
        self.words = solve([[s.crossing for s in loop if s.crossing] for loop in self.loops])
        self.over = {}
        for i, loop in enumerate(self.loops):
            word = iter(self.words[i])
            for s in loop:
                if s.crossing and next(word) > 0:
                    self.over[s.crossing] = (i, s)
