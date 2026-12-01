"""Column-vector affine transforms in SVG [a b c d e f] order."""
import math

IDENTITY = (1., 0., 0., 1., 0., 0.)
LIMIT = 1e12


def bounded(value):
    if not math.isfinite(value) or abs(value) > LIMIT:
        raise ValueError("coordinate or matrix coefficient exceeds the finite ±1e12 range")
    return value if value else 0.0


def concat(left, right):
    a, b, c, d, e, f = left
    g, h, i, j, k, l = right
    return tuple(map(bounded, (a*g+c*h, b*g+d*h, a*i+c*j, b*i+d*j,
                               a*k+c*l+e, b*k+d*l+f)))


def point(matrix, x, y):
    a, b, c, d, e, f = matrix
    return [bounded(a*x+c*y+e), bounded(b*x+d*y+f)]


def transform(op, args):
    if op == "translate":
        x, y = args
        return (1, 0, 0, 1, x, y)
    if op == "scale":
        x, y = args
        return (x, 0, 0, y, 0, 0)
    if op == "rotate":
        angle = args[0] % 360
        quadrants = {0:(1,0), 90:(0,1), 180:(-1,0), 270:(0,-1)}
        if angle in quadrants:
            cos, sin = quadrants[angle]
        else:
            cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return (cos, sin, -sin, cos, 0, 0)
    return tuple(args)
