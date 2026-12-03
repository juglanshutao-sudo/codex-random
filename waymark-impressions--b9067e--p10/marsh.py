"""Public saltworks survey, route logic and original cut-stamp matrices."""
from itertools import product

COLS = "ABCDE"
ROWS = range(1, 7)
COMPASS = ("north", "east", "south", "west")
DELTA = ((0, -1), (1, 0), (0, 1), (-1, 0))
SITES = {f"{col}{row}" for col in COLS for row in ROWS}
START = "B2"
# Each edge gives the name and the two marks, in the direction printed.
BRIDGES = [
    ("B2", "C2", "Reed", "nick", "cup"), ("B2", "B3", "Reed", "nick", "loop"),
    ("B2", "B1", "Reed", "cup", "nick"), ("C3", "B3", "Skein", "fork", "wheel"),
    ("C3", "D3", "Skein", "fork", "nick"), ("C3", "C2", "Skein", "wheel", "fork"),
    ("B4", "C4", "Tern", "shell", "dot"), ("B4", "A4", "Tern", "shell", "loop"),
    ("B4", "B3", "Tern", "loop", "shell"), ("C5", "D5", "Comb", "eye", "cup"),
    ("C5", "C4", "Comb", "eye", "star"), ("C5", "B5", "Comb", "star", "eye"),
]
FIXTURES = {
    "C3": "winch", "C1": "winch", "A3": "bell", "B4": "steps", "B2": "steps",
    "D2": "ladle", "C5": "kiln", "D4": "rake", "B6": "rake",
}
CLUES = [
    ("Reed", "nick", "right", "winch"), ("Skein", "fork", "left", "steps"),
    ("Tern", "shell", "right", "kiln"), ("Comb", "eye", "left", "rake"),
]
WAYBILLS = [
    "Salt grass has swallowed the painted Reed signs. Find a Reed bridge. On your way onto it, find the nick. Cross; swing right and go one post. Search the winch.",
    "The packers called a coil of brine rope a skein. On a Skein bridge the near stone carries a fork. Cross; keep your shoulders in line, then turn left. Take one length to the steps.",
    "The terns used to fish along every settling pan. Take a Tern bridge with a shell on your entry stone. At its far post turn right. Go one length to the kiln.",
    "Every rake left a comb in the wet bed. Choose a Comb bridge with an eye at your end. Cross it. Turn left, walk one length and look beneath the rake.",
]
NAMES = ["Rack", "Spindle", "Pan", "Gull"]
COLORS = ["#973d2f", "#235467", "#776020", "#3b6552"]
# First position is a printed clockwise rotation relative to the bed.
RAW_TURNS = (1, 3, 2, 0)
SIZE = 9
BASE = (
    ".........",
    "......##.",
    "......#..",
    ".#######.",
    ".#..#..#.",
    ".#..#..#.",
    ".#..#..#.",
    "#########",
    "#...#.#.#",
)
FULL = {(x, y) for y, line in enumerate(BASE) for x, ch in enumerate(line) if ch == "#"}
# Each surviving letter identifies a complete carving, including a tell.
TELLS = ((0, 8), (4, 8), (6, 8), (8, 8))
SPARE = (2, 8)
LAYERS = [set() for _ in range(4)]
for i, cell in enumerate(sorted(FULL.difference(TELLS), key=lambda p: (p[1], p[0]))):
    LAYERS[i % 4].add(cell)
for i, cell in enumerate(TELLS):
    LAYERS[i].add(cell)
# Survey catalog, clockwise from the upper-left of the map.
BRASSES = [
    ("A2", "A1", "loop", (FULL | {SPARE}) - {TELLS[0]}),
    ("C2", "D2", "tooth", FULL),
    ("E4", "E3", "reed", (FULL | {SPARE}) - {TELLS[1]}),
    ("E6", "E5", "wheel", (FULL | {SPARE}) - {TELLS[2]}),
    ("A6", "B6", "shell", (FULL | {SPARE}) - {TELLS[3]}),
]

# The directional field survey lives on the map. The archive lists workers' pockets separately.
REVERSE_CUTS = ("eye", "star", "fork", "nick", "cup")
POCKETS = {
    "porter": ("cup", "loop", "star"),
    "boiler": ("nick", "reed", "shell"),
    "raker": ("eye", "fork", "tooth", "wheel"),
}


def neighbor(site, bearing):
    x = COLS.index(site[0]) + DELTA[bearing][0]
    y = int(site[1:]) + DELTA[bearing][1]
    if 0 <= x < len(COLS) and y in ROWS:
        return f"{COLS[x]}{y}"
    return None


def route_rows(start, clue):
    name, mark, hand, goal = clue
    for a, b, label, ab, ba in BRIDGES:
        if start not in (a, b) or label != name:
            continue
        mid, face, reverse = (b, ab, ba) if start == a else (a, ba, ab)
        bearing = next(i for i in range(4) if neighbor(start, i) == mid)
        end = neighbor(mid, (bearing + (1 if hand == "right" else -1)) % 4)
        fixture = FIXTURES.get(end, "bare post")
        yield dict(start=start, via=mid, end=end, face=face, reverse=reverse,
                   bearing=COMPASS[bearing], fixture=fixture,
                   face_ok=face == mark, goal_ok=end is not None and fixture == goal)


def rotate_cell(cell, turns):
    x, y = cell
    for _ in range(turns % 4):
        x, y = SIZE - 1 - y, x
    return (x, y)


def rotate(cells, turns):
    return {rotate_cell(cell, turns) for cell in cells}


def composite(turns):
    return set.union(*(rotate(layer, turn) for layer, turn in zip(LAYERS, turns, strict=True)))


def proof():
    start = START
    stages = []
    for i, clue in enumerate(CLUES):
        rows = list(route_rows(start, clue))
        winners = [r for r in rows if r["face_ok"] and r["goal_ok"]]
        assert len(rows) == 3 and sum(r["face_ok"] for r in rows) == 2
        assert any(not r["face_ok"] and r["reverse"] == clue[1] for r in rows)
        assert len(winners) == 1
        start = winners[0]["end"]
        stages.append(dict(stage=i + 1, branches=rows, winner=start))
    results = []
    for turns in product(range(4), repeat=4):
        art = composite(turns)
        matches = [b for a, b, face, plaque in BRASSES if art == plaque]
        if matches:
            results.append([list(turns), matches])
    assert results == [[[0, 0, 0, 0], ["D2"]]]
    withheld = []
    for i in range(4):
        positive = set.union(*(layer for j, layer in enumerate(LAYERS) if j != i))
        compatible = [b for a, b, face, plaque in BRASSES if positive <= plaque]
        assert len(compatible) == 2
        withheld.append(compatible)
    art = [shape for _, _, _, shape in BRASSES]
    union = set.union(*art)
    distances = [len(a ^ b) for i, a in enumerate(art) for b in art[i+1:]]
    populations = [len(p) for p in art]
    assert len(set(populations)) == 1 and all(len(union - p) == 1 for p in art)
    assert distances == [2] * 10
    return dict(stages=stages, tested_orientations=256, matches=results, missing_stamp_candidates=withheld,
                candidate_ink_counts=populations, union_size=len(union), pairwise_distances=distances)


if __name__ == "__main__":
    import json
    print(json.dumps(proof(), indent=2))
