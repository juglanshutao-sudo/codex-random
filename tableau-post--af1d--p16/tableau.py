"""Word RSK. All public coordinates and positions are one-based."""

from bisect import bisect_left, bisect_right


class InvalidInput(ValueError):
    """A user-supplied word, tableau or certificate is malformed."""


def alphabet(values):
    """Check that all tokens belong to one totally ordered JSON alphabet."""
    kind = None
    for i, value in enumerate(values, 1):
        if type(value) not in (int, str):
            raise InvalidInput(f"symbol {i}: expected a string or integer")
        if kind and type(value) is not kind:
            raise InvalidInput(f"symbol {i}: mixed string and integer alphabets")
        if isinstance(value, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise InvalidInput(f"symbol {i}: unpaired Unicode surrogate")
        kind = type(value)


def validate_pair(p, q):
    """Return recording-label locations in order after checking both tableaux."""
    for name, rows in (("P", p), ("Q", q)):
        if not isinstance(rows, list):
            raise InvalidInput(f"{name}: expected an array of rows")
        for r, row in enumerate(rows):
            if not isinstance(row, list) or not row:
                raise InvalidInput(f"{name} row {r+1}: expected a nonempty array")
            if r and len(row) > len(rows[r-1]):
                raise InvalidInput(f"{name} row {r+1}: longer than the preceding row")
    if list(map(len, p)) != list(map(len, q)):
        raise InvalidInput("P and Q must have identical shape")
    alphabet(x for row in p for x in row)
    size = sum(map(len, p))
    locations = [None] * size
    for r, row in enumerate(p):
        for c, value in enumerate(row):
            label = q[r][c]
            if type(label) is not int or not 1 <= label <= size:
                raise InvalidInput(f"Q[{r+1},{c+1}]: expected an integer from 1 to {size}")
            if locations[label-1] is not None:
                raise InvalidInput(f"Q[{r+1},{c+1}]: duplicate recording label {label}")
            locations[label-1] = (r, c)
            if c and row[c-1] > value:
                raise InvalidInput(f"P[{r+1},{c+1}]: row must be weakly increasing")
            if r and p[r-1][c] >= value:
                raise InvalidInput(f"P[{r+1},{c+1}]: column must be strictly increasing")
            if (c and q[r][c-1] >= label) or (r and q[r-1][c] >= label):
                raise InvalidInput(f"Q[{r+1},{c+1}]: rows and columns must strictly increase")
    return locations


def forward(word, visit=None):
    """Insert a list of symbols. Optional visit(event, P, Q) sees live tables."""
    if not isinstance(word, list):
        raise InvalidInput("word must be a JSON array")
    alphabet(word)
    p, q = [], []
    for step, symbol in enumerate(word, 1):
        carry = symbol
        route = [] if visit else None
        for r, row in enumerate(p):
            c = bisect_right(row, carry)
            if c == len(row):
                break
            displaced = row[c]
            if visit:
                route.append([r+1, c+1, displaced, carry])
            row[c] = carry
            carry = displaced
        else:
            r, c = len(p), 0
            p.append([])
            q.append([])
        p[r].append(carry)
        q[r].append(step)
        if visit:
            route.append([r+1, c+1, None, carry])
            visit({"step": step, "symbol": symbol, "corner": [r+1, c+1],
                   "route": route, "shape": list(map(len, p))}, p, q)
    return p, q


def reverse(p, q, visit=None):
    """Validate the input, copy it, then unbump in descending label order."""
    locations = validate_pair(p, q)
    p, q = [row[:] for row in p], [row[:] for row in q]
    word = [None] * len(locations)
    for i in range(len(locations)-1, -1, -1):
        r, c = locations[i]
        carry = p[r].pop()
        q[r].pop()
        if not p[r]:
            p.pop()
            q.pop()
        route = [[r+1, c+1, carry, None]] if visit else None
        for above in range(r-1, -1, -1):
            row = p[above]
            j = bisect_left(row, carry) - 1
            displaced = row[j]
            if visit:
                route.append([above+1, j+1, displaced, carry])
            row[j] = carry
            carry = displaced
        word[i] = carry
        if visit:
            visit({"step": i+1, "symbol": carry, "corner": [r+1, c+1],
                   "route": route, "shape": list(map(len, p))}, p, q)
    return word


def _witness(ranks, weak):
    """Patience sorting with predecessor links, returning positions in the word."""
    tails, tail_positions = [], []
    parent = [-1] * len(ranks)
    bound = bisect_right if weak else bisect_left
    for i, rank in enumerate(ranks):
        length = bound(tails, rank)
        if length:
            parent[i] = tail_positions[length-1]
        if length == len(tails):
            tails.append(rank)
            tail_positions.append(i)
        else:
            tails[length], tail_positions[length] = rank, i
    i = tail_positions[-1] if tails else -1
    positions = []
    while i != -1:
        positions.append(i+1)
        i = parent[i]
    return positions[::-1]


def certificate(word, p, q):
    """Build deterministic witnesses independent of the row change log."""
    corners = [[r+1, c+1] for r, c in validate_pair(p, q)]
    ordering = {value: i for i, value in enumerate(sorted(set(word)))}
    ranks = [ordering[x] for x in word]
    increasing = _witness(ranks, weak=True)
    decreasing = _witness([-rank for rank in ranks], weak=False)
    shape = list(map(len, p))
    if len(increasing) != (shape[0] if shape else 0) or len(decreasing) != len(shape):
        raise ValueError("subsequence lengths disagree with the tableau shape")
    return {"shape": shape, "growth_cells": corners,
            "weakly_increasing_positions": increasing,
            "strictly_decreasing_positions": decreasing}
