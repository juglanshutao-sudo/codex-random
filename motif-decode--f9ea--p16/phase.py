"""Align six cyclic intervals while retaining their order around the loop."""
from math import dist
from statistics import fmean


def roll(vector, offset):
    return vector[offset:] + vector[:offset]


def align(template, observed, cyclic):
    """Return the template rotated into the observed tap order, plus its shift."""
    if not cyclic:
        return template, 0
    candidates = [(roll(template, i), i) for i in range(len(template))]
    return min(candidates, key=lambda pair: dist(pair[0], observed))


def fitted_center(vectors, cyclic):
    """Alternating least squares of aligned observations in centered log space."""
    def average(observations):
        return [fmean(column) for column in zip(*observations)]

    if not cyclic or len(vectors) == 1:
        return average(vectors)
    # Every observed vector is already in the correct class. Choose a real
    # reference before averaging so rotated copies do not flatten the pattern.
    center = vectors[0]
    previous = None
    for _ in range(32):
        assignments = [align(x, center, True) for x in vectors]
        rotations = tuple(i for _, i in assignments)
        if rotations == previous:
            break
        center = average([v for v, _ in assignments])
        previous = rotations
    return center
