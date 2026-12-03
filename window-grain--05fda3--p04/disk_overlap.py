"""Second moment of a uniform circular window on the unit flat torus."""
import math
import numpy as np


def torus_disk_variance(points, radius):
    """Include all overlapping periodic images for 0 < r <= half a period."""
    if not 0 < radius <= .5:
        raise ValueError("radius must be in (0, .5]")
    points = np.asarray(points, dtype=float)
    first, second = np.triu_indices(len(points), 1)
    delta = points[first] - points[second]
    delta -= np.rint(delta)
    area = math.pi * radius**2
    contributions = [len(points)*area, -(len(points)*area)**2]
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            dist = np.hypot(delta[:,0]+dx, delta[:,1]+dy)
            u = dist[dist < 2*radius] / (2*radius)
            # Each term is twice a pair's disk intersection in the second moment.
            lenses = 4*radius**2 * (np.arccos(u) - u*np.sqrt((1-u)*(1+u)))
            contributions.append(float(np.sum(lenses, dtype=np.float64)))
    return max(0.0, math.fsum(contributions))
