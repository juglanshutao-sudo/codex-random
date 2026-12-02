"""Rectangular switch holes, clockwise angles, millimetres and screen y."""
from math import cos, sin, radians, hypot

EPS = 1e-7


def rotate(x, y, degrees):
    a = radians(degrees)
    return x*cos(a) - y*sin(a), x*sin(a) + y*cos(a)


def rectangle(cx, cy, width, height, degrees):
    points = []
    for dx, dy in ((-1,-1), (1,-1), (1,1), (-1,1)):
        x, y = rotate(dx*width/2, dy*height/2, degrees)
        points.append((cx+x, cy+y))
    return points


def classify(a, b):
    """Use the two distinct edge normals of each rectangle."""
    smallest = float('inf')
    for shape in (a, b):
        for i in (0, 1):
            dx = shape[i+1][0] - shape[i][0]
            dy = shape[i+1][1] - shape[i][1]
            length = hypot(dx, dy)
            nx, ny = -dy/length, dx/length
            p = [x*nx+y*ny for x,y in a]
            q = [x*nx+y*ny for x,y in b]
            depth = min(max(p)-min(q), max(q)-min(p))
            if depth < -EPS:
                return 'separate'
            smallest = min(smallest, depth)
    return 'touch' if smallest <= EPS else 'overlap'
