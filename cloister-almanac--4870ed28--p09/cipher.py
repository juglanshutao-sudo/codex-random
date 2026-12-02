"""Vertical Cistercian positional notation, in paper coordinates (y grows down)."""
from datetime import date

# Normalised endpoints in the upper-right corner. Reflections change position.
TOP = (0, -3, 2, -3)
MID = (0, -1, 2, -1)
DOWN = (0, -3, 2, -1)
UP = (0, -1, 2, -3)
SIDE = (2, -3, 2, -1)
STAFF = (0, -3, 0, 3)
DIGITS = [(), (TOP,), (MID,), (DOWN,), (UP,), (TOP, UP),
          (SIDE,), (TOP, SIDE), (MID, SIDE), (TOP, MID, SIDE)]
PLACES = [(1, 1, 1), (10, -1, 1), (100, 1, -1), (1000, -1, -1)]


def canonical(line):
    a, b, c, d = line
    return (a, b, c, d) if (a, b) < (c, d) else (c, d, a, b)


def reflect(line, sx, sy):
    a, b, c, d = line
    return canonical((a * sx, b * sy, c * sx, d * sy))


def encode(n):
    if type(n) is not int or not 1 <= n <= 9999:
        raise ValueError("number must be an integer in 1..9999")
    lines = [STAFF]
    for place, sx, sy in PLACES:
        digit = n // place % 10
        lines.extend(reflect(line, sx, sy) for line in DIGITS[digit])
    return lines


def decode(lines):
    if not isinstance(lines, (tuple, list)):
        raise ValueError("supply an array of four-integer line segments")
    strokes = set()
    for line in lines:
        if (not isinstance(line, (tuple, list)) or len(line) != 4
                or any(type(v) is not int for v in line)):
            raise ValueError("each segment needs four integer coordinates")
        stroke = canonical(line)
        if stroke in strokes:
            raise ValueError("duplicate stroke")
        strokes.add(stroke)
    if STAFF not in strokes:
        raise ValueError("missing central stave")
    strokes.remove(STAFF)
    n = 0
    for place, sx, sy in PLACES:
        alphabet = [frozenset(reflect(l, sx, sy) for l in d) for d in DIGITS]
        local = strokes.intersection(set.union(set(), *alphabet))
        if local not in alphabet:
            raise ValueError("unrecognised quadrant")
        n += place * alphabet.index(local)
        strokes -= local
    if strokes or not n:
        raise ValueError("invalid or empty numeral")
    return n


def encode_date(d):
    return encode(100 * d.month + d.day)


def decode_date(year, strokes):
    month, day = divmod(decode(strokes), 100)
    return date(year, month, day)
