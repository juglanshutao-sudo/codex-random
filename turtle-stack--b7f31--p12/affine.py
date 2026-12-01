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


def device_probe(matrix, x, y):
    """Solve the stored binary-float affine system, including rank-deficient cases."""
    from fractions import Fraction

    a, b, c, d, e, f = map(Fraction, matrix)
    u, v = Fraction(x) - e, Fraction(y) - f
    result = {"device": [x, y]}
    determinant = a*d - b*c

    def coordinates(values):
        # Preserve mathematical solutions too large for the input domain or float64.
        return [float(n) if abs(n) <= LIMIT else str(n) for n in values]

    if determinant:
        local = ((u*d-c*v)/determinant, (a*v-b*u)/determinant)
        result.update(rank=2, preimage="point", local=coordinates(local),
                      local_in_range=all(abs(n) <= LIMIT for n in local))
        return result

    if not any((a, b, c, d)):
        result.update(rank=0, preimage="empty" if u or v else "plane",
                      reason="the transform maps every local point to its translation")
        return result

    if a*v != b*u or c*v != d*u:
        result.update(rank=1, preimage="empty",
                      reason="the device point lies outside the image line")
        return result

    # Solve a single surviving row. Give the closest point to the local origin
    # plus the free direction, normalized to keep its largest component at one.
    h, k, rhs = (a, c, u) if a or c else (b, d, v)
    squared_length = h*h + k*k
    scale = max(abs(h), abs(k))
    result.update(rank=1, preimage="line",
                  anchor=coordinates((h*rhs/squared_length, k*rhs/squared_length)),
                  direction=coordinates((-k/scale, h/scale)),
                  reason="one local direction collapses to zero")
    return result
