"""Independent 24-sticker model. No cubie transitions, triples or twist coordinates."""

# For each face: its normal, the vector pointing right, and the vector pointing up
# on a photograph seen from outside that face. x=R, y=U, z=F.
VIEWS = {
    "U": ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
    "R": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "F": ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    "D": ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    "L": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "B": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
}


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def clockwise(vector, axis):
    x, y, z = vector
    a, b, c = axis
    # Rotation through -90 degrees about the outward unit normal.
    cross = (y * c - z * b, z * a - x * c, x * b - y * a)
    along = dot(vector, axis)
    return tuple(k + along * n for k, n in zip(cross, axis))


def permutations():
    sites = []
    for normal, right, up in VIEWS.values():
        for dy in (1, -1):
            for dx in (-1, 1):
                position = tuple(n + dx * r + dy * u for n, r, u in zip(normal, right, up))
                sites.append((position, normal))
    moves = {}
    for face, (axis, _, _) in VIEWS.items():
        targets = []
        for position, normal in sites:
            if dot(position, axis) == 1:
                position = clockwise(position, axis)
                normal = clockwise(normal, axis)
            targets.append(sites.index((position, normal)))
        moves[face] = targets
    return moves


TARGET = permutations()


def quarter(facelets, face):
    result = list(facelets)
    for source, target in enumerate(TARGET[face]):
        result[target] = facelets[source]
    return "".join(result)
