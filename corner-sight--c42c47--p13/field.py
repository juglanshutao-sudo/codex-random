"""Exact shared-bearing sweep for the two square-wall conventions."""
from collections import defaultdict
from fractions import Fraction
from math import gcd

from geometry import crossings


def compare(grid, origin):
    ox, oy = origin
    walls = {(x, y) for y, row in enumerate(grid) for x, c in enumerate(row) if c == '#'}
    layers = [list(row) for row in grid]  # '.' stays hidden unless a ray reaches it.
    differences = []
    rays = defaultdict(list)
    for y, row in enumerate(grid):
        for x, tile in enumerate(row):
            if tile == '#':
                continue
            if not walls or (x, y) == origin:
                layers[y][x] = '+'
                continue
            dx, dy = x - ox, y - oy
            distance = gcd(abs(dx), abs(dy))
            rays[dx // distance, dy // distance].append((distance, (x, y)))

    for targets in rays.values():
        targets.sort()
        far, end = targets[-1]
        index = 0
        first = None
        for num, den, cell, grazed in crossings(origin, end):
            if cell in walls:
                break  # Both policies block this and every farther target.
            if first is None and grazed:
                touched = [list(p) for p in grazed if p in walls]
                if touched:
                    # Parameter in units of primitive center-to-center displacement.
                    first = Fraction(num * far, den), touched
            distance, target = targets[index]
            if cell != target:
                continue
            x, y = target
            layers[y][x] = '!' if first else '+'
            if first:
                differences.append(dict(target=[x, y], closed_first=dict(t=str(first[0] / distance), cells=first[1])))
            index += 1
            if index == len(targets):
                break
    differences.sort(key=lambda item: item['target'][::-1])
    rows = [''.join(row) for row in layers]
    counts = {name: sum(row.count(char) for row in rows)
              for name, char in [('both_visible','+'), ('open_only','!'), ('both_blocked','.'), ('walls','#')]}
    return dict(schema='corner-sight/field-1', grid=grid, origin=list(origin),
                rows=rows, counts=counts, differences=differences)
