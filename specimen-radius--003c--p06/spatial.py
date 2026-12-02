"""Spherical distance and a balanced k-d tree over unit vectors."""
from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_M = 6_371_008.8
Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Site:
    id: str
    name: str
    lat: float
    lon: float
    source: str = ""


@dataclass(frozen=True)
class Match:
    metres: float
    site: Site


@dataclass
class Node:
    point: Vector
    site: Site
    axis: int
    left: Node | None
    right: Node | None


def vector(lat: float, lon: float) -> Vector:
    if abs(lat) == 90:
        return (0.0, 0.0, math.copysign(1.0, lat))
    lat, lon = math.radians(lat), math.radians(-180 if lon == 180 else lon)
    return (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))


def arc(a: Vector, b: Vector) -> float:
    x, y, z = a
    u, v, w = b
    cross = math.hypot(y*w - z*v, z*u - x*w, x*v - y*u)
    return EARTH_M * math.atan2(cross, x*u + y*v + z*w)


def build(points, depth=0) -> Node | None:
    if not points:
        return None
    axis = depth % 3
    points.sort(key=lambda entry: (entry[0][axis], entry[1].id))
    middle = len(points) // 2
    point, site = points[middle]
    return Node(point, site, axis, build(points[:middle], depth+1), build(points[middle+1:], depth+1))


class SiteIndex:
    def __init__(self, sites):
        self.root = build([(vector(site.lat, site.lon), site) for site in sites])
        if self.root is None:
            raise ValueError("Institution table contains no sites")

    def query(self, lat: float, lon: float, radius_m: float) -> tuple[Match, list[Match]]:
        target = vector(lat, lon)
        limit = 2 * math.sin(min(radius_m / EARTH_M, math.pi) / 2)
        closest_chord = math.inf
        nearest = None
        matches = []

        def visit(node):
            nonlocal closest_chord, nearest
            if node is None:
                return
            chord = math.dist(target, node.point)
            # A few machine epsilons keep branch pruning conservative at boundaries.
            if chord <= max(limit, closest_chord) + 1e-14:
                dist = arc(target, node.point)
                if nearest is None or (dist, node.site.id) < (nearest.metres, nearest.site.id):
                    nearest, closest_chord = Match(dist, node.site), chord
                if dist <= radius_m:
                    matches.append(Match(dist, node.site))
            split = target[node.axis] - node.point[node.axis]
            near, far = (node.left, node.right) if split < 0 else (node.right, node.left)
            visit(near)
            if abs(split) <= max(limit, closest_chord) + 1e-14:
                visit(far)

        visit(self.root)
        matches.sort(key=lambda m: (m.metres, m.site.id))
        return nearest, matches
