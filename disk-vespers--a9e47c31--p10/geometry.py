"""Right hyperbolic triangle chambers in the open Poincaré disk."""
from collections import deque
from dataclasses import dataclass
from math import acosh, cos, pi, sin, tan, tanh
import cmath


def to_origin(point, origin):
    return (point - origin) / (1 - origin.conjugate() * point)


def from_origin(point, origin):
    return (point + origin) / (1 + origin.conjugate() * point)


def reflect(point, start, end):
    """Move start to 0, reflect about a diameter, then move back."""
    axis = to_origin(end, start)
    return from_origin(axis / axis.conjugate() * to_origin(point, start).conjugate(), start)


def chamber(p, q):
    if p < 3 or q < 3 or (p - 2) * (q - 2) <= 4:
        raise ValueError("angles must sum to less than pi")
    a, b = pi / p, pi / q
    foot = tanh(acosh(cos(b) / sin(a)) / 2)
    corner = tanh(acosh(1 / (tan(a) * tan(b))) / 2) * cmath.exp(1j * a)
    return (0j, complex(foot), corner)


def key(vertices):
    # Ordered vertices preserve angle labels; compare at a scale far below
    # the smallest chamber in the supported edition range.
    return tuple((round(z.real, 8), round(z.imag, 8)) for z in vertices)


@dataclass(frozen=True)
class Tile:
    vertices: tuple
    depth: int


def tile_ball(p, q, depth):
    initial = chamber(p, q)
    pending = deque([Tile(initial, 0)])
    seen = {key(initial)}
    while pending:
        tile = pending.popleft()
        yield tile
        if tile.depth == depth:
            continue
        for side in range(3):
            vertices = list(tile.vertices)
            vertices[side] = reflect(vertices[side], vertices[(side+1)%3], vertices[(side+2)%3])
            code = key(vertices)
            if code not in seen:
                seen.add(code)
                pending.append(Tile(tuple(vertices), tile.depth + 1))


def placement(tile):
    """The isometry taking the fundamental chamber into this one."""
    origin, foot, _ = tile.vertices
    direction = to_origin(foot, origin)
    direction /= abs(direction)
    if tile.depth % 2:
        return lambda z: from_origin(direction * z.conjugate(), origin)
    return lambda z: from_origin(direction * z, origin)


def sector_ball(p, q, depth):
    """Walk only the closed wedge between the two mirrors at the origin.

    The wedge is geodesically convex. Reflecting its contents through the
    dihedral stabilizer fills the disk with equal-depth sectors.
    """
    initial = chamber(p, q)
    pending = deque([Tile(initial, 0)])
    seen = {key(initial)}
    while pending:
        tile = pending.popleft()
        yield tile
        if tile.depth == depth:
            continue
        for side in range(3):
            vertices = list(tile.vertices)
            vertices[side] = reflect(vertices[side], vertices[(side+1)%3], vertices[(side+2)%3])
            angle = cmath.phase(sum(vertices))
            if angle < 0 or angle > pi / p:
                continue
            code = key(vertices)
            if code not in seen:
                seen.add(code)
                pending.append(Tile(tuple(vertices), tile.depth + 1))
