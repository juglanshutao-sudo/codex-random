"""Independent V0 oracle. Join mirror faces and neighbouring faces into components."""
from collections import defaultdict
from itertools import product
import json

def signatures(rows):
    width, height = len(rows[0]), len(rows)
    sockets = sum(row.count("?") for row in rows)
    for values in product("/\\", repeat=sockets):
        mirrors = iter(values)
        cells = [[next(mirrors) if ch == "?" else ch for ch in row] for row in rows]
        yield "".join(values), port_map(cells, width, height)

def port_map(cells, width, height):
    components = {}
    def root(p):
        while p in components:
            p = components[p]
        return p
    def join(a, b):
        a, b = root(a), root(b)
        if a != b:
            components[a] = b
    contacts = []
    contacts.extend((x, 0, "N") for x in range(width))
    contacts.extend((width-1, y, "E") for y in range(height))
    contacts.extend((x, height-1, "S") for x in reversed(range(width)))
    contacts.extend((0, y, "W") for y in reversed(range(height)))
    for y, row in enumerate(cells):
        for x, tile in enumerate(row):
            pairs = {"/": ("NW", "SE"), "\\": ("NE", "SW"), ".": ("NS", "WE")}[tile]
            for a, b in pairs:
                join((x, y, a), (x, y, b))
            if x:
                join((x, y, "W"), (x-1, y, "E"))
            if y:
                join((x, y, "N"), (x, y-1, "S"))
    pairs = defaultdict(list)
    for i, p in enumerate(contacts):
        pairs[root(p)].append(i)
    assert all(len(group) == 2 for group in pairs.values())
    return tuple(next(j for j in pairs[root(p)] if i != j) for i, p in enumerate(contacts))

if __name__ == "__main__":
    boards = {"handedness": ["?"], "four corners": ["??","??"], "sparse rectangle": ["?.?",".?."]}
    result = {}
    for name, rows in boards.items():
        result[name] = [{"layout": layout, "exits_zero_based": sig} for layout,sig in signatures(rows)]
    print(json.dumps(result, indent=2))
