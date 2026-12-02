"""Four-shaft rising-shed namedraft geometry, in physical working order."""
def repair(shafts):
    out, edits = [], []
    for i, a in enumerate(shafts):
        b = shafts[(i + 1) % len(shafts)]
        out.append(a)
        if (a - b) % 2 == 0:
            bridge = a % 4 + 1
            edits.append(dict(after_letter=i + 1, end=len(out) + 1, shaft=bridge,
                              seam=i == len(shafts) - 1))
            out.append(bridge)
    return out, edits


def ring_runs(bits):
    """(value, zero-based start, length or None, wraps seam)."""
    n = len(bits)
    starts = [i for i, v in enumerate(bits) if v != bits[i - 1]]
    if not starts:
        return [(bits[0], 0, None, True)]
    return [(bits[i], i, (j - i) % n, j <= i and j != 0)
            for i, j in zip(starts, starts[1:] + starts[:1])]


def crossings(threading, treadling, tieup):
    return [[shaft in tieup[t - 1] for shaft in threading] for t in treadling]


def floats(grid):
    records = []
    for axis, lines in [('weft', grid), ('warp', zip(*grid))]:
        for i, line in enumerate(lines, 1):
            for lifted, start, length, wraps in ring_runs(line):
                face = 'front' if lifted == (axis == 'warp') else 'back'
                records.append(dict(yarn=axis, line=i, face=face, start=start+1,
                                    length=length, crosses_seam=wraps))
    return records
