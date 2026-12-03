"""Independent local-coordinate exact integration; no calls to the production solver."""
from fractions import Fraction as F
from math import gcd


def walk(data):
    h, v = data['h'], data['v']
    first = sheet = data['sheet']
    a, b = data['dx'], data['dy']
    sx = x = F(data['x'])
    sy = y = F(data['y'])
    time, path = F(0), []
    # Every primitive period has at most |a'|+|b'| crossings and at most n lifts.
    limit = len(h) * ((abs(a) + abs(b)) // gcd(a, b)) + 1
    for _ in range(limit):
        tx = ((1 if a > 0 else 0) - x) / a if a else None
        ty = ((1 if b > 0 else 0) - y) / b if b else None
        step = min(t for t in (tx, ty) if t is not None)
        hit = (sx-x) / a if a else (sy-y) / b
        if sheet == first and 0 < hit <= step and x+a*hit == sx and y+b*hit == sy:
            path.append([str(time+hit), sheet, 'return', str(sx), str(sy)])
            return path
        time += step
        x, y = x+a*step, y+b*step
        if tx == ty:
            path.append([str(time), sheet, 'vertex', str(x), str(y)])
            return path
        edge = ('R' if a > 0 else 'L') if tx == step else ('U' if b > 0 else 'D')
        path.append([str(time), sheet, edge, str(x), str(y)])
        if edge == 'R':
            sheet, x = h[sheet-1], F(0)
        elif edge == 'L':
            sheet, x = h.index(sheet)+1, F(1)
        elif edge == 'U':
            sheet, y = v[sheet-1], F(0)
        else:
            sheet, y = v.index(sheet)+1, F(1)
    raise AssertionError('finite-cover crossing bound exceeded')
