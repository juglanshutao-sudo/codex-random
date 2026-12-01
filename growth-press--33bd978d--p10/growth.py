"""A closed two-dimensional chain under local growth and finite-range repulsion."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.spatial import cKDTree


@dataclass(frozen=True)
class Settings:
    seed: int = 731
    rate: float = 0.005
    reach: float = 10
    mold: str = "oval"


MOLDS = {"oval": (86., 72.), "capsule": (98., 56.), "round": (79., 79.)}


def touches_itself(points):
    """Detect non-neighbour segment contact with a midpoint broad phase."""
    ends = np.roll(points, -1, axis=0)
    mid = (points + ends) * .5
    lengths = np.linalg.norm(ends-points, axis=1)
    pairs = cKDTree(mid).query_pairs(lengths.max()+1e-9, output_type="ndarray")
    gap = pairs[:, 1]-pairs[:, 0]
    i, j = pairs[(gap > 1) & (gap < len(points)-1)].T
    a, b, c, d = points[i], ends[i], points[j], ends[j]
    lo = np.maximum(np.minimum(a,b), np.minimum(c,d))
    hi = np.minimum(np.maximum(a,b), np.maximum(c,d))
    use = np.all(lo <= hi+1e-9, axis=1)
    a, b, c, d = a[use], b[use], c[use], d[use]

    def sign(u, v):
        det = u[:,0]*v[:,1]-u[:,1]*v[:,0]
        return np.where(abs(det) <= 1e-9, 0, np.sign(det))

    ab, cd = b-a, d-c
    return bool(np.any((sign(ab,c-a)*sign(ab,d-a) <= 0) &
                       (sign(cd,a-c)*sign(cd,b-c) <= 0)))


class Growth:
    def __init__(self, settings):
        self.settings = settings
        rng = np.random.Generator(np.random.PCG64(settings.seed))
        self.phases = rng.uniform(0, math.tau, 8)
        a = np.linspace(0, math.tau, 44, endpoint=False)
        r = 1 + .13*np.sin(3*a+self.phases[0]) + .085*np.sin(5*a+self.phases[1])
        r += .045*np.sin(7*a+self.phases[2]) + .018*rng.normal(size=len(a))
        self.xy = np.column_stack((29*np.cos(a)*r, 24*np.sin(a)*r))
        self.rest = np.linalg.norm(np.roll(self.xy, -1, axis=0)-self.xy, axis=1)
        self.time = 0

    def step(self):
        xy = self.xy
        n = len(xy)
        edge = np.roll(xy, -1, axis=0) - xy
        lengths = np.linalg.norm(edge, axis=1)
        direction = edge / np.maximum(lengths[:, None], 1e-10)
        x, y = xy.T
        # Heterogeneous strain persists as vertices divide in a smooth field.
        p = self.phases
        field = 1 + .38*np.sin(.041*x+p[3])*np.cos(.049*y+p[4])
        field += .18*np.cos(.07*x-.034*y+p[5])
        axes = np.array(MOLDS[self.settings.mold])
        # Ink needs room between folds. Taper new material as the mold fills.
        available_area = math.pi * axes.prod()
        occupied = self.rest.sum() * max(5, self.settings.reach*.66) / available_area
        allowance = np.clip((.89-occupied)/.39, 0, 1)
        self.rest *= 1 + self.settings.rate*field*allowance
        spring = .43*(lengths-self.rest)[:, None]*direction
        force = spring - np.roll(spring, 1, axis=0)
        force += .11*(np.roll(xy, -1, axis=0)+np.roll(xy, 1, axis=0)-2*xy)
        reach = self.settings.reach
        pairs = cKDTree(xy).query_pairs(reach, output_type="ndarray")
        gap = pairs[:, 1]-pairs[:, 0]
        # Adjacent springs communicate contour tension. Nonlocal pairs repel.
        a, b = pairs[(gap > 1) & (gap < n-1)].T
        delta = xy[a]-xy[b]
        dist = np.maximum(np.linalg.norm(delta, axis=1), 1e-10)
        repel = delta*(1.3*(1-dist/reach)**2 / dist)[:, None]
        np.add.at(force, a, repel)
        np.add.at(force, b, -repel)

        # Bounded travel prevents a point from tunnelling far through one step.
        force /= np.maximum(1, np.linalg.norm(force, axis=1)/1.25)[:, None]
        moved = xy + force
        moved /= np.maximum(1, np.linalg.norm(moved/axes, axis=1))[:, None]

        # A short line search leaves the last simple polygon intact if a
        # crowded update would cross or touch a non-neighbouring edge.
        for _ in range(5):
            if not touches_itself(moved):
                break
            moved = (xy+moved)*.5
        else:
            moved = xy

        # Divide stretched edges once they carry enough rest material.
        span = np.linalg.norm(np.roll(moved, -1, axis=0)-moved, axis=1)
        split = (self.rest > 6.7) & (span > 3.7)
        if split.any():
            idx = np.arange(n) + np.cumsum(split) - split
            new_xy = np.empty((n + split.sum(), 2))
            new_rest = np.empty(len(new_xy))
            new_xy[idx] = moved
            new_xy[idx[split]+1] = ((moved+np.roll(moved, -1, axis=0))*.5)[split]
            rest = np.where(split, self.rest/2, self.rest)
            new_rest[idx] = rest
            new_rest[idx[split]+1] = rest[split]
            moved, self.rest = new_xy, new_rest
        self.xy = moved
        self.time += 1


def evolution(settings, samples):
    chain = Growth(settings)
    selected = set(samples)
    frames = {}
    for t in range(max(selected)+1):
        if t in selected:
            frames[t] = chain.xy.copy()
        if t < max(selected):
            chain.step()
    return frames


def perimeter(points):
    return float(np.linalg.norm(np.roll(points, -1, axis=0)-points, axis=1).sum())
