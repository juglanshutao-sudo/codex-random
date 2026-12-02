"""Pinhole geometry for a straight stair flight. All coordinates in mm."""
from dataclasses import dataclass
from math import isfinite


def number(value, name, minimum=None):
    if type(value) not in (float, int) or not isfinite(value) or abs(value) > 1e6:
        raise ValueError(f"{name}: expected finite millimetres, magnitude ≤ 1000000")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be ≥ {minimum}")
    return value


@dataclass(frozen=True)
class Eye:
    x: float
    distance: float
    height: float


@dataclass(frozen=True)
class Face:
    index: int
    width: float
    rise: float
    run: float
    depth: float
    top: float


def layout(config):
    width = number(config['width_mm'], 'width_mm', 1)
    raw = config['steps']
    if not isinstance(raw, list) or not 1 <= len(raw) <= 128:
        raise ValueError("steps: expected 1 to 128 measured pairs [rise_mm, run_mm]")
    faces = []
    depth = top = 0
    for idx, pair in enumerate(raw, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"step {idx}: expected [rise_mm, run_mm]")
        rise, run = [number(v, f'step {idx}', 1) for v in pair]
        top += rise
        faces.append(Face(idx, width, rise, run, depth, top))
        depth += run
    return faces


def eye_from(values, width):
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('eye must be [x_from_left, distance_in_front, height_above_floor]')
    eye = Eye(number(values[0], 'eye x', 0), number(values[1], 'distance', 1),
              number(values[2], 'eye height', 0))
    if eye.x > width:
        raise ValueError('eye must lie within flight width')
    return eye


def project(face, eye, x, v):
    """(x, v) is physical position from this riser's top left.
    Returned screen coordinates at the first riser plane use y down."""
    k = eye.distance / (eye.distance + face.depth)
    return (eye.x + (x - eye.x) * k,
            -(eye.height + (face.top - v - eye.height) * k))


def unproject(face, eye, sx, sy):
    k_inv = (eye.distance + face.depth) / eye.distance
    return (eye.x + (sx - eye.x) * k_inv,
            face.top - eye.height + (sy + eye.height) * k_inv)


def visible(faces, eye):
    """Return visible physical height measured downward from each top edge.

    For an eye within the flight width, all rays ending on a farther riser
    stay inside every nearer width. A horizontal tread's elevation angle
    takes its maximum over its two endpoints. Its far endpoint coincides
    with the bottom of the following riser, which is already bounded.
    """
    horizon = float('-inf')
    spans = []
    for face in faces:
        dist = face.depth + eye.distance
        cutoff = max(face.top - face.rise, eye.height + horizon * dist)
        spans.append(max(0.0, min(face.rise, face.top - cutoff)))
        horizon = max(horizon, (face.top - eye.height) / dist,
                      (face.top - eye.height) / (dist + face.run))
    return spans
