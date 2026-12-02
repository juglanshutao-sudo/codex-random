"""Corner-level pocket cube in a fixed URFDLB frame."""

from collections import Counter, defaultdict
from dataclasses import dataclass

FACES = "URFDLB"
SOLVED = "".join(face * 4 for face in FACES)
CORNERS = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
# Each triple follows the letters of the slot name, with U/D first.
LABELS = (
    ("U4", "R1", "F2"), ("U3", "F1", "L2"),
    ("U1", "L1", "B2"), ("U2", "B1", "R2"),
    ("D2", "F4", "R3"), ("D1", "L4", "F3"),
    ("D3", "B4", "L3"), ("D4", "R4", "B3"),
)
INDICES = tuple(tuple(4 * FACES.index(label[0]) + int(label[1]) - 1
                      for label in triple) for triple in LABELS)
# Source slot at each destination and orientation increase for a clockwise turn.
IDENTITY = tuple(range(8))
ZERO = (0,) * 8
QUARTER = {
    "U": ((3, 0, 1, 2, 4, 5, 6, 7), ZERO),
    "R": ((4, 1, 2, 0, 7, 5, 6, 3), (2, 0, 0, 1, 1, 0, 0, 2)),
    "F": ((1, 5, 2, 3, 0, 4, 6, 7), (1, 2, 0, 0, 2, 1, 0, 0)),
    "D": ((0, 1, 2, 3, 5, 6, 7, 4), ZERO),
    "L": ((0, 2, 6, 3, 4, 1, 5, 7), (0, 1, 2, 0, 0, 2, 1, 0)),
    "B": ((0, 1, 3, 7, 4, 5, 2, 6), (0, 0, 1, 2, 0, 0, 2, 1)),
}


@dataclass(frozen=True)
class State:
    pieces: tuple
    twists: tuple

    def quarter(self, face):
        sources, delta = QUARTER[face]
        return State(tuple(self.pieces[s] for s in sources),
                     tuple((self.twists[s] + d) % 3 for s, d in zip(sources, delta)))

    def facelets(self):
        result = [""] * 24
        for indices, piece, twist in zip(INDICES, self.pieces, self.twists):
            colors = CORNERS[piece]
            for i, sticker in enumerate(indices):
                result[sticker] = colors[(i - twist) % 3]
        return "".join(result)


class InputIssue(ValueError):
    def __init__(self, code, message, **witness):
        super().__init__(message)
        self.code = code
        self.witness = witness


def normalize(raw):
    """Permit whitespace between any stickers. Sticker symbols are uppercase."""
    facelets = "".join(raw.split())
    if len(facelets) != 24:
        raise InputIssue("length", f"Expected 24 stickers, found {len(facelets)}.",
                         count=len(facelets))
    for i, symbol in enumerate(facelets):
        if symbol not in FACES:
            label = f"{FACES[i // 4]}{i % 4 + 1}"
            raise InputIssue("symbol", f"{label} contains {symbol!r}. Use U R F D L B.",
                             facelet=label, symbol=symbol)
    return facelets


def decode(facelets):
    counts = Counter(facelets)
    wrong = {f: counts[f] for f in FACES if counts[f] != 4}
    if wrong:
        raise InputIssue("color-count", "Each face letter must occur four times.",
                         observed=wrong)
    pieces, twists = [], []
    locations = defaultdict(list)
    for name, indices, labels in zip(CORNERS, INDICES, LABELS):
        colors = "".join(facelets[i] for i in indices)
        match = next((i for i, home in enumerate(CORNERS)
                      if sorted(home) == sorted(colors)), None)
        if match is None:
            raise InputIssue("unknown-corner", f"{name} has an impossible color triple {colors}.",
                             slot=name, stickers=dict(zip(labels, colors)))
        home = CORNERS[match]
        twist = colors.index(home[0])
        if colors[twist:] + colors[:twist] != home:
            raise InputIssue("mirror", f"{name} shows a mirror image of {home}.",
                             slot=name, expected_cycle=home, stickers=dict(zip(labels, colors)))
        pieces.append(match)
        twists.append(twist)
        locations[home].append(name)

    duplicates = {p: slots for p, slots in locations.items() if len(slots) > 1}
    if duplicates:
        raise InputIssue("inventory", "Each physical corner must appear exactly once.",
                         duplicate_slots=duplicates, missing=[p for p in CORNERS if p not in locations])
    residue = sum(twists) % 3
    if residue:
        raise InputIssue("twist-sum", f"Corner twists total {sum(twists)}, remainder {residue} modulo 3.",
                         residue=residue, twists=dict(zip(CORNERS, twists)))
    return State(tuple(pieces), tuple(twists))


def parse_moves(sequence):
    moves = []
    i = 0
    while i < len(sequence):
        if sequence[i].isspace():
            i += 1
            continue
        face = sequence[i]
        if face not in FACES:
            raise InputIssue("notation", f"Unexpected move character {face!r} at column {i + 1}.",
                             column=i + 1, character=face)
        i += 1
        turns = 1
        if i < len(sequence) and sequence[i] in ("2", "'", "′"):
            turns = 2 if sequence[i] == "2" else 3
            i += 1
        moves.append((face, turns))
    return moves


def inverse(moves):
    return [(face, 4 - turns) for face, turns in reversed(moves)]


def format_moves(moves):
    return " ".join(face + ("", "", "2", "'")[turns] for face, turns in moves)
