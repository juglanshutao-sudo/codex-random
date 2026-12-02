"""Planar three-revolute-joint geometry in metres and radians."""
import numpy as np


def joints(lengths, q):
    angles = np.cumsum(q, dtype=np.float64)
    vectors = np.column_stack((np.cos(angles), np.sin(angles))) * np.asarray(lengths)[:, None]
    return np.vstack((np.zeros(2), np.cumsum(vectors, axis=0)))


def fk(lengths, q):
    return joints(lengths, q)[-1]


def jacobian(lengths, q):
    points = joints(lengths, q)
    radii = points[-1] - points[:-1]
    return np.vstack((-radii[:, 1], radii[:, 0]))
